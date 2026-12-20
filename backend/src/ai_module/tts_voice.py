import asyncio
import base64
import tempfile
from pathlib import Path

from playwright.async_api import Page

from config import (
    MIC_SINK,
    MIC_SOURCE,
    SARVAM_TTS_LANGUAGE_CODE,
    SARVAM_TTS_LOUDNESS,
    SARVAM_TTS_MODEL,
    SARVAM_TTS_PACE,
    SARVAM_TTS_PITCH,
    SARVAM_TTS_SPEAKER,
    SPEAK_DELAY_SECONDS,
    SPEAK_ON_JOIN,
)
from meet_page import MICROPHONE_OFF_BUTTON, MICROPHONE_ON_BUTTON


SAY_FILE = Path(__file__).resolve().parent / "say.txt"


class TtsVoice:
    def __init__(self, run_cmd, get_sarvam_client):
        self.run_cmd = run_cmd
        self.get_sarvam_client = get_sarvam_client
        self._interrupted = asyncio.Event()
        self._interrupt_generation = 0

    def interrupt(self) -> None:
        self._interrupt_generation += 1
        self._interrupted.set()

    async def _wait_or_interrupted(
        self,
        timeout: float,
        interrupted: asyncio.Event,
    ) -> bool:
        try:
            await asyncio.wait_for(interrupted.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            return False
        return True

    async def _play_segment(self, wav_path: Path, interrupted: asyncio.Event) -> bool:
        playback = asyncio.create_task(
            self.run_cmd("paplay", f"--device={MIC_SINK}", str(wav_path))
        )
        interrupt_wait = asyncio.create_task(interrupted.wait())
        try:
            done, _ = await asyncio.wait(
                (playback, interrupt_wait),
                return_when=asyncio.FIRST_COMPLETED,
            )
            if interrupt_wait in done:
                playback.cancel()
                await asyncio.gather(playback, return_exceptions=True)
                return False

            code, _, error = playback.result()
            if code != 0:
                print(f"Playback failed: {error}")
            return not interrupted.is_set()
        finally:
            if not playback.done():
                playback.cancel()
            if not interrupt_wait.done():
                interrupt_wait.cancel()
            await asyncio.gather(playback, interrupt_wait, return_exceptions=True)

    @staticmethod
    def _synthesize(client, text: str) -> list[bytes]:
        response = client.text_to_speech.convert(
            text=text,
            model=SARVAM_TTS_MODEL,
            speaker=SARVAM_TTS_SPEAKER,
            language_code=SARVAM_TTS_LANGUAGE_CODE,
            pace=SARVAM_TTS_PACE,
            pitch=SARVAM_TTS_PITCH,
            loudness=SARVAM_TTS_LOUDNESS,
            output_audio_codec="wav",
        )
        return [base64.b64decode(audio) for audio in response.audios]

    async def setup_virtual_mic(self) -> list[str]:
        modules = []

        _, sinks, _ = await self.run_cmd("pactl", "list", "short", "sinks")
        if not any(
            len(line.split("\t")) > 1 and line.split("\t")[1] == MIC_SINK
            for line in sinks.splitlines()
        ):
            code, output, error = await self.run_cmd(
                "pactl",
                "load-module",
                "module-null-sink",
                f"sink_name={MIC_SINK}",
                "sink_properties=device.description=MeetMic",
            )
            if code != 0:
                raise RuntimeError(f"Could not create virtual mic sink: {error}")
            modules.append(output.strip())

        _, sources, _ = await self.run_cmd("pactl", "list", "short", "sources")
        if not any(
            len(line.split("\t")) > 1 and line.split("\t")[1] == MIC_SOURCE
            for line in sources.splitlines()
        ):
            code, output, error = await self.run_cmd(
                "pactl",
                "load-module",
                "module-remap-source",
                f"master={MIC_SINK}.monitor",
                f"source_name={MIC_SOURCE}",
                "source_properties=device.description=MeetMicSource",
            )
            if code != 0:
                raise RuntimeError(f"Could not create virtual mic source: {error}")
            modules.append(output.strip())

        await self.run_cmd("pactl", "set-default-source", MIC_SOURCE)
        print(f"Virtual microphone ready ('{MIC_SOURCE}').")
        return modules

    async def set_meet_mic(self, page: Page, on: bool) -> bool:
        await page.mouse.move(600, 600)
        await page.wait_for_timeout(300)

        wanted = MICROPHONE_ON_BUTTON if on else MICROPHONE_OFF_BUTTON
        click = MICROPHONE_OFF_BUTTON if on else MICROPHONE_ON_BUTTON

        for _ in range(6):
            if await page.get_by_role("button", name=wanted).count():
                return True
            button = page.get_by_role("button", name=click).first
            try:
                if await button.count():
                    await button.click(timeout=2_000)
            except Exception:
                pass
            await page.wait_for_timeout(500)
        return False

    async def speak(
        self,
        page: Page,
        text: str,
        expected_generation: int | None = None,
    ) -> None:
        text = text.strip()
        if not text:
            return

        if expected_generation is None:
            expected_generation = self._interrupt_generation
        if expected_generation != self._interrupt_generation:
            return
        self._interrupted = asyncio.Event()
        interrupted = self._interrupted

        client = self.get_sarvam_client()
        if client is None:
            print("Sarvam TTS client is not initialized.")
            return
        try:
            audio_segments = await asyncio.to_thread(self._synthesize, client, text)
        except Exception as error:
            print(f"Sarvam text-to-speech failed: {error}")
            return
        if not audio_segments:
            print("Sarvam text-to-speech returned no audio.")
            return

        if interrupted.is_set():
            return

        print(f"Speaking: {text}")
        if not await self.set_meet_mic(page, on=True):
            print("Could not unmute the microphone in Meet.")
            return

        try:
            if await self._wait_or_interrupted(0.2, interrupted):
                return
            for audio_segment in audio_segments:
                if interrupted.is_set():
                    return
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as audio_file:
                    audio_file.write(audio_segment)
                    wav_path = Path(audio_file.name)
                try:
                    if not await self._play_segment(wav_path, interrupted):
                        return
                finally:
                    wav_path.unlink(missing_ok=True)
            await self._wait_or_interrupted(0.2, interrupted)
        finally:
            await self.set_meet_mic(page, on=False)
            if interrupted.is_set():
                print("Speech interrupted.")
            else:
                print("Done speaking.")

    async def speak_loop(self, page: Page) -> None:
        await asyncio.sleep(SPEAK_DELAY_SECONDS)

        if SPEAK_ON_JOIN:
            await self.speak(page, SPEAK_ON_JOIN)

        print(f"Write text to {SAY_FILE} to make the bot speak.")

        while True:
            try:
                if SAY_FILE.exists():
                    text = SAY_FILE.read_text(encoding="utf-8").strip()
                    SAY_FILE.unlink()
                    if text:
                        await self.speak(page, text)
            except Exception as error:
                print(f"Speak error: {error}")
            await asyncio.sleep(1)