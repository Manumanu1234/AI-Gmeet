"""Run a database-backed interview through Google Meet audio."""

from __future__ import annotations

import asyncio
import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

SOURCE_DIRECTORY = Path(__file__).resolve().parents[2]
BACKEND_DIRECTORY = SOURCE_DIRECTORY.parent
MEET_BOT_DIRECTORY = SOURCE_DIRECTORY / "meet-bot"
for directory in (
	str(BACKEND_DIRECTORY),
	str(SOURCE_DIRECTORY),
	str(MEET_BOT_DIRECTORY),
):
	if directory not in sys.path:
		sys.path.insert(0, directory)

meet_bot_spec = importlib.util.spec_from_file_location(
	"meet_bot",
	MEET_BOT_DIRECTORY / "meet_bot.py",
)
if meet_bot_spec is None or meet_bot_spec.loader is None:
	raise ImportError(f"Could not load Meet bot from {MEET_BOT_DIRECTORY}.")
meet_bot_module = importlib.util.module_from_spec(meet_bot_spec)
sys.modules.setdefault("meet_bot", meet_bot_module)
meet_bot_spec.loader.exec_module(meet_bot_module)
MeetBot = meet_bot_module.MeetBot
from src.ai_module.langgraph_agent.main_graph import (
	MEET_BOT_EXIT_SIGNAL,
	build_interview_graph,
	initialize_interview,
	load_interview_data_from_db,
)
from src.ai_module.after_interview_review import generate_and_save_review


def _bot_exit_state(
	interview_data: dict,
	exit_code: int | None,
	error: str | None = None,
) -> dict:
	state = {
		**interview_data,
		**initialize_interview(interview_data),
		"interview_status": "bot_exited",
		"bot_exit_code": exit_code,
	}
	if error:
		state["bot_exit_error"] = error
	return state


async def run_interview(event_id: int, meet_url: str | None = None) -> dict:
	interview_data = load_interview_data_from_db(event_id)
	saved_meet_url = interview_data.pop("meet_link")
	meet_url = meet_url or saved_meet_url
	transcripts: asyncio.Queue[tuple[str, int]] = asyncio.Queue()
	bot_exit_event = asyncio.Event()
	bot = MeetBot(meet_url=meet_url, enable_speak_loop=False)
	speech_generation = 0
	active_response_generation: int | None = None
	pending_transcripts: list[str] = []

	def on_speech_started() -> int:
		nonlocal speech_generation
		speech_generation += 1
		bot.tts.interrupt()
		return speech_generation

	def on_transcript(text: str, generation: int) -> None:
		transcripts.put_nowait((text, generation))

	bot.ai.speech_started_callback = on_speech_started
	bot.ai.transcript_callback = on_transcript

	async def next_transcript() -> tuple[str, int] | str:
		nonlocal active_response_generation
		if bot_exit_event.is_set():
			return MEET_BOT_EXIT_SIGNAL

		while True:
			transcript_task = asyncio.create_task(transcripts.get())
			exit_task = asyncio.create_task(bot_exit_event.wait())
			try:
				done, _ = await asyncio.wait(
					(transcript_task, exit_task),
					return_when=asyncio.FIRST_COMPLETED,
				)
				if exit_task in done:
					return MEET_BOT_EXIT_SIGNAL
				text, generation = transcript_task.result()
				if text:
					pending_transcripts.append(text)
				if generation == speech_generation:
					if not pending_transcripts:
						continue
					active_response_generation = generation
					return " ".join(pending_transcripts), generation
			finally:
				for task in (transcript_task, exit_task):
					if not task.done():
						task.cancel()
				await asyncio.gather(transcript_task, exit_task, return_exceptions=True)

	async def speak_response(text: str) -> None:
		nonlocal pending_transcripts
		if bot_exit_event.is_set():
			return
		if bot.page is None:
			raise RuntimeError("Cannot speak before the Meet bot has joined.")
		expected_generation = active_response_generation
		if expected_generation is not None:
			pending_transcripts = []
		if expected_generation is None:
			expected_generation = 0
		if expected_generation != speech_generation:
			return
		await bot.tts.speak(
			bot.page,
			text,
			expected_generation=expected_generation,
		)

	def is_current_turn(generation: int) -> bool:
		return generation == speech_generation

	graph = build_interview_graph(
		candidate_input_provider=next_transcript,
		response_handler=speak_response,
		turn_is_current=is_current_turn,
	)
	meet_task = asyncio.create_task(bot.join())
	joined_task = asyncio.create_task(bot.joined_event.wait())
	graph_task = None
	try:
		done, _ = await asyncio.wait(
			(meet_task, joined_task),
			return_when=asyncio.FIRST_COMPLETED,
		)
		if not bot.joined_event.is_set():
			exit_code = None
			error = None
			if meet_task in done:
				try:
					exit_code = meet_task.result()
				except Exception as exception:
					error = str(exception)
			bot_exit_event.set()
			print(f"Meet bot exited before joining (exit code: {exit_code}).")
			return _bot_exit_state(interview_data, exit_code, error)

		joined_task.cancel()
		graph_task = asyncio.create_task(graph.ainvoke(interview_data))
		done, _ = await asyncio.wait(
			(meet_task, graph_task),
			return_when=asyncio.FIRST_COMPLETED,
		)
		if graph_task in done:
			return graph_task.result()

		exit_code = None
		error = None
		try:
			exit_code = meet_task.result()
		except Exception as exception:
			error = str(exception)
		bot_exit_event.set()
		print(f"Meet bot exited during the interview (exit code: {exit_code}).")
		try:
			final_state = await graph_task
		except Exception as exception:
			print(f"Interview graph stopped after bot exit: {exception}")
			final_state = _bot_exit_state(interview_data, exit_code, error)
			final_state["graph_error"] = str(exception)
		final_state["bot_exit_code"] = exit_code
		if error:
			final_state["bot_exit_error"] = error
		if final_state.get("interview_status") != "completed":
			final_state["interview_status"] = "bot_exited"
		return final_state
	finally:
		if bot.joined_event.is_set() and not meet_task.done():
			try:
				await bot.leave_meeting()
			except Exception as error:
				print(f"Could not leave Google Meet cleanly: {error}")
		for task in (meet_task, joined_task, graph_task):
			if task is not None and not task.done():
				task.cancel()
		await asyncio.gather(
			*(task for task in (meet_task, joined_task, graph_task) if task is not None),
			return_exceptions=True,
		)


def main() -> None:
	parser = argparse.ArgumentParser(description="Run an interview and generate its review.")
	parser.add_argument("event_id", nargs="?", help="Interview event ID")
	parser.add_argument("--meet-url", help="Google Meet URL; defaults to MEET_URL")
	args = parser.parse_args()
	event_id_text = args.event_id or input("Interview event ID: ").strip()
	if not event_id_text.isdecimal():
		raise ValueError("Event ID must be a positive integer.")
	meet_url = args.meet_url or os.getenv("MEET_URL")
	if not meet_url and sys.stdin.isatty():
		meet_url = input("Meet URL (press Enter to use the saved event link): ").strip() or None
	event_id = int(event_id_text)
	final_state = asyncio.run(run_interview(event_id, meet_url))
	has_candidate_turns = any(
		message.get("speaker") == "candidate"
		for message in final_state.get("conversation_history", [])
	)
	if final_state.get("answers") or has_candidate_turns:
		try:
			final_state["after_interview_review"] = asyncio.run(
				generate_and_save_review(event_id, final_state)
			)
			final_state["after_interview_review_status"] = "completed"
		except Exception as error:
			final_state["after_interview_review_status"] = "failed"
			final_state["after_interview_review_error"] = str(error)
			print(f"Post-interview review failed: {error}", file=sys.stderr)
	else:
		final_state["after_interview_review_status"] = "not_generated"
	print("\nFinal interview state:")
	print(json.dumps(
		final_state,
		indent=2,
		ensure_ascii=True,
		default=lambda value: value.model_dump(mode="json") if hasattr(value, "model_dump") else str(value),
	))
	if final_state.get("after_interview_review_status") == "failed":
		raise SystemExit(1)


if __name__ == "__main__":
	main()