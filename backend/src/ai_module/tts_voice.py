import asyncio
import tempfile
from pathlib import Path

from playwright.async_api import Page

from config import MIC_SINK, MIC_SOURCE, SPEAK_DELAY_SECONDS, SPEAK_ON_JOIN, TTS_SPEED, TTS_VOICE
from meet_page import MICROPHONE_OFF_BUTTON, MICROPHONE_ON_BUTTON


SAY_FILE = Path(__file__).resolve().parent / "say.txt"


class TtsVoice:
    def __init__(self, run_cmd):
        self.run_cmd = run_cmd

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

    async def speak(self, page: Page, text: str) -> None:
        text = text.strip()
        if not text:
            return

        wav_path = Path(tempfile.gettempdir()) / "meet_tts.wav"
        code, _, error = await self.run_cmd(
            "espeak-ng",
            "-v",
            TTS_VOICE,
            "-s",
            str(TTS_SPEED),
            "-w",
            str(wav_path),
            text,
        )
        if code != 0:
            print(f"Text-to-speech failed: {error} (install espeak-ng)")
            return

        print(f"Speaking: {text}")
        if not await self.set_meet_mic(page, on=True):
            print("Could not unmute the microphone in Meet.")
            return

        await asyncio.sleep(1.0)
        code, _, error = await self.run_cmd(
            "paplay", f"--device={MIC_SINK}", str(wav_path)
        )
        if code != 0:
            print(f"Playback failed: {error}")
        await asyncio.sleep(0.7)

        await self.set_meet_mic(page, on=False)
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