import asyncio
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from src.db.dbengine import SessionLocal
from src.db.dbschema import Event, JobApplication

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone="UTC")
INTERVIEW_LAUNCHER = (
    Path(__file__).resolve().parents[1]
    / "ai_module"
    / "langgraph_agent"
    / "merge_pipeline.py"
)
_running_processes: dict[int, asyncio.subprocess.Process] = {}
_monitor_tasks: set[asyncio.Task] = set()


def _format_interview_time(starts_at: datetime) -> str:
    if starts_at.tzinfo is None:
        starts_at = starts_at.replace(tzinfo=timezone.utc)
    return starts_at.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _claim_due_interviews() -> list[tuple[int, str, str, datetime]]:
    checked_at = datetime.now(timezone.utc)
    print(f"[interview_scheduler] Checking interviews at {_format_interview_time(checked_at)}", flush=True)
    db = SessionLocal()
    try:
        scheduled_events = db.query(Event, JobApplication.full_name).join(
            JobApplication,
            JobApplication.id == Event.application_id,
        ).filter(
            Event.status.in_(("scheduled", "notifying", "in_progress")),
        ).order_by(Event.starts_at.asc()).all()
        candidate_names = {}
        for event, candidate_name in scheduled_events:
            candidate_names[event.id] = candidate_name
            print(
                f"[interview_scheduler] {candidate_name} | "
                f"interview time: {_format_interview_time(event.starts_at)} | "
                f"status: {event.status}",
                flush=True,
            )
        if not scheduled_events:
            print("[interview_scheduler] No scheduled interviews found.", flush=True)

        active_event = db.query(Event.id).filter(Event.status.in_(("notifying", "in_progress"))).first()
        if active_event is not None:
            print("[interview_scheduler] An interview is active; waiting before starting another.", flush=True)
            return []

        due_events = db.query(Event).filter(
            Event.starts_at <= checked_at,
            Event.status == "scheduled",
        ).order_by(Event.starts_at.asc()).with_for_update(skip_locked=True).limit(1).all()
        claimed = []
        triggered_at = datetime.now(timezone.utc)
        for event in due_events:
            event.status = "notifying"
            event.triggered_at = triggered_at
            candidate_name = candidate_names.get(event.id, event.title)
            print(
                f"[interview_scheduler] Due now: {candidate_name} | "
                f"interview time: {_format_interview_time(event.starts_at)}",
                flush=True,
            )
            claimed.append((event.id, event.meet_link, candidate_name, event.starts_at))
        db.commit()
        return claimed
    except Exception:
        db.rollback()
        logger.exception("Could not claim due interviews")
        return []
    finally:
        db.close()


def _set_event_status(event_id: int, status: str) -> bool:
    db = SessionLocal()
    try:
        event = db.get(Event, event_id)
        if event is None:
            return False
        event.status = status
        db.commit()
        return True
    except Exception:
        db.rollback()
        logger.exception("Could not set event %s status to %s", event_id, status)
        return False
    finally:
        db.close()


async def trigger_interview(event_id: int, meet_link: str) -> asyncio.subprocess.Process:
    parsed_link = urlsplit(meet_link)
    if parsed_link.scheme != "https" or (parsed_link.hostname or "").lower() != "meet.google.com":
        raise ValueError("Scheduled interview link must use https://meet.google.com")

    process = await asyncio.create_subprocess_exec(
        sys.executable,
        str(INTERVIEW_LAUNCHER),
        str(event_id),
        env={**os.environ, "MEET_URL": meet_link},
    )
    if not await asyncio.to_thread(_set_event_status, event_id, "in_progress"):
        process.terminate()
        await process.wait()
        raise RuntimeError(f"Could not mark interview event {event_id} as in progress")

    _running_processes[event_id] = process
    task = asyncio.create_task(_monitor_interview(event_id, process))
    _monitor_tasks.add(task)
    task.add_done_callback(_monitor_tasks.discard)
    return process


async def _monitor_interview(event_id: int, process: asyncio.subprocess.Process) -> None:
    try:
        return_code = await process.wait()
        await asyncio.to_thread(_set_event_status, event_id, "completed" if return_code == 0 else "failed")
        if return_code != 0:
            logger.error("Interview bot exited with code %s for event %s", return_code, event_id)
    except asyncio.CancelledError:
        if process.returncode is None:
            process.terminate()
            await process.wait()
        await asyncio.to_thread(_set_event_status, event_id, "failed")
        raise
    except Exception:
        logger.exception("Could not monitor interview bot for event %s", event_id)
        await asyncio.to_thread(_set_event_status, event_id, "failed")
    finally:
        _running_processes.pop(event_id, None)


async def check_interviews() -> None:
    due_events = await asyncio.to_thread(_claim_due_interviews)
    for event_id, meet_link, candidate_name, starts_at in due_events:
        try:
            print(
                f"[interview_scheduler] Starting interview for {candidate_name} "
                f"at {_format_interview_time(starts_at)}",
                flush=True,
            )
            await trigger_interview(event_id, meet_link)
        except Exception:
            logger.exception("Could not start interview workflow for event %s", event_id)
            await asyncio.to_thread(_set_event_status, event_id, "failed")


def start_interview_scheduler() -> None:
    if scheduler.running:
        return
    scheduler.add_job(
        check_interviews,
        "interval",
        seconds=10,
        id="interview_scheduler",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Interview scheduler started")


async def stop_interview_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
        await asyncio.sleep(0)
    for process in _running_processes.values():
        if process.returncode is None:
            try:
                process.terminate()
            except ProcessLookupError:
                pass
    if _monitor_tasks:
        await asyncio.gather(*_monitor_tasks, return_exceptions=True)