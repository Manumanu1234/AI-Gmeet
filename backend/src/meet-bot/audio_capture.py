import asyncio
import collections

from ai_module.stt_voice import AiModule
from config import (
    FRAME_MS,
    MAX_SEGMENT_SECONDS,
    MIC_SINK,
    MIN_SEGMENT_MS,
    PREROLL_FRAMES,
    SAMPLE_RATE,
    SPEECH_START_FRAMES,
    SILENCE_END_MS,
    SINK_NAME,
    SPEECH_RMS_THRESHOLD,
)


class AudioCapture:
    async def run_cmd(self, *args):
        try:
            proc = await asyncio.create_subprocess_exec(
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except FileNotFoundError:
            return 127, "", f"{args[0]} not found"

        try:
            out, err = await proc.communicate()
        except asyncio.CancelledError:
            if proc.returncode is None:
                proc.terminate()
            await proc.communicate()
            raise
        return (
            proc.returncode,
            out.decode(errors="replace").strip(),
            err.decode(errors="replace").strip(),
        )

    async def ensure_audio_server(self) -> None:
        code, _, _ = await self.run_cmd("pactl", "info")
        if code == 0:
            return
        if code == 127:
            raise RuntimeError(
                "pactl not found. Install pulseaudio-utils "
                "(pacman: pipewire-pulse pulseaudio-utils)."
            )

        print("Audio server not running; trying to start PulseAudio...")
        await self.run_cmd("pulseaudio", "--start", "--exit-idle-time=-1")

        for _ in range(10):
            await asyncio.sleep(0.5)
            code, _, _ = await self.run_cmd("pactl", "info")
            if code == 0:
                return

        raise RuntimeError(
            "No PulseAudio/PipeWire server reachable. Start one first, e.g. "
            "`systemctl --user start pipewire-pulse` or `pulseaudio --start`."
        )

    async def setup_sink(self):
        await self.ensure_audio_server()
        _, sinks, _ = await self.run_cmd("pactl", "list", "short", "sinks")
        exists = any(
            len(line.split("\t")) > 1 and line.split("\t")[1] == SINK_NAME
            for line in sinks.splitlines()
        )

        module_id = None
        if exists:
            print(f"Virtual sink '{SINK_NAME}' already exists.")
        else:
            code, out, err = await self.run_cmd(
                "pactl",
                "load-module",
                "module-null-sink",
                f"sink_name={SINK_NAME}",
                "sink_properties=device.description=MeetCapture",
            )
            if code != 0:
                raise RuntimeError(f"Could not create virtual sink: {err}")
            module_id = out.strip()
            print(f"Created virtual sink '{SINK_NAME}'.")

        await self.run_cmd("pactl", "set-default-sink", SINK_NAME)
        _, sources, _ = await self.run_cmd("pactl", "list", "short", "sources")
        if f"{SINK_NAME}.monitor" not in sources:
            raise RuntimeError(
                f"Monitor source '{SINK_NAME}.monitor' not found."
            )
        return module_id

    async def route_streams_to_sink(self) -> None:
        while True:
            try:
                _, sinks, _ = await self.run_cmd("pactl", "list", "short", "sinks")
                sink_index = None
                mic_index = None
                for line in sinks.splitlines():
                    parts = line.split("\t")
                    if len(parts) > 1 and parts[1] == SINK_NAME:
                        sink_index = parts[0]
                    if len(parts) > 1 and parts[1] == MIC_SINK:
                        mic_index = parts[0]

                if sink_index is not None:
                    _, inputs, _ = await self.run_cmd(
                        "pactl",
                        "list",
                        "short",
                        "sink-inputs",
                    )
                    for line in inputs.splitlines():
                        parts = line.split("\t")
                        if len(parts) > 1 and parts[1] not in (
                            sink_index,
                            mic_index,
                        ):
                            await self.run_cmd(
                                "pactl",
                                "move-sink-input",
                                parts[0],
                                SINK_NAME,
                            )
            except Exception:
                pass
            await asyncio.sleep(3)

    async def capture(self, ai_module: AiModule) -> None:
        import numpy as np

        print(f"Capturing audio from '{SINK_NAME}.monitor'...")
        proc = await asyncio.create_subprocess_exec(
            "parec",
            f"--device={SINK_NAME}.monitor",
            "--format=s16le",
            f"--rate={SAMPLE_RATE}",
            "--channels=1",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )

        queue: asyncio.Queue[tuple[bytes, int]] = asyncio.Queue()
        worker = asyncio.create_task(ai_module.transcription_worker(queue))
        frame_bytes = SAMPLE_RATE * FRAME_MS // 1000 * 2
        max_silent_frames = SILENCE_END_MS // FRAME_MS
        min_bytes = SAMPLE_RATE * MIN_SEGMENT_MS // 1000 * 2
        max_bytes = SAMPLE_RATE * MAX_SEGMENT_SECONDS * 2
        preroll = collections.deque(maxlen=PREROLL_FRAMES)
        pending_speech = collections.deque(maxlen=SPEECH_START_FRAMES)
        segment = bytearray()
        in_speech = False
        silent_frames = 0
        speech_bytes = 0
        segment_generation = 0

        def finish_segment():
            nonlocal segment, in_speech, silent_frames, speech_bytes
            if speech_bytes >= min_bytes:
                queue.put_nowait((bytes(segment), segment_generation))
            elif ai_module.transcript_callback is not None:
                ai_module.transcript_callback("", segment_generation)
            segment = bytearray()
            in_speech = False
            silent_frames = 0
            speech_bytes = 0

        try:
            while True:
                frame = await proc.stdout.readexactly(frame_bytes)
                samples = np.frombuffer(frame, dtype=np.int16).astype(np.float32)
                rms = float(np.sqrt(np.mean(samples ** 2)))

                if rms >= SPEECH_RMS_THRESHOLD:
                    if not in_speech:
                        pending_speech.append(frame)
                        if len(pending_speech) == pending_speech.maxlen:
                            in_speech = True
                            for old_frame in preroll:
                                segment.extend(old_frame)
                            for speech_frame in pending_speech:
                                segment.extend(speech_frame)
                            speech_bytes = sum(len(speech_frame) for speech_frame in pending_speech)
                            pending_speech.clear()
                            preroll.clear()
                            if ai_module.speech_started_callback is not None:
                                segment_generation = ai_module.speech_started_callback()
                            else:
                                segment_generation = 0
                    else:
                        segment += frame
                        speech_bytes += len(frame)
                    if in_speech:
                        silent_frames = 0
                elif in_speech:
                    segment += frame
                    silent_frames += 1
                    if silent_frames >= max_silent_frames:
                        finish_segment()
                else:
                    preroll.extend(pending_speech)
                    pending_speech.clear()
                    preroll.append(frame)

                if in_speech and len(segment) >= max_bytes:
                    finish_segment()
        except asyncio.IncompleteReadError:
            print("Audio capture stopped: parec ended.")
        finally:
            if in_speech:
                finish_segment()

            try:
                await asyncio.wait_for(queue.join(), timeout=120)
            except asyncio.TimeoutError:
                print("Timed out waiting for queued Sarvam transcriptions.")
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
            if proc.returncode is None:
                proc.terminate()
