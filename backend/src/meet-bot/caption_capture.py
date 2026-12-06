import asyncio
import time
from datetime import datetime

from config import CAPTION_SETTLE_SECONDS, TRANSCRIPT_FILE
from meet_page import MeetPage
from page_scripts import CAPTIONS_JS


class CaptionCapture:
    def emit(self, speaker: str, text: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{stamp}] {speaker}: {text}"
        print(line, flush=True)

        if TRANSCRIPT_FILE is not None:
            try:
                with open(TRANSCRIPT_FILE, "a", encoding="utf-8") as file:
                    file.write(line + "\n")
            except OSError:
                pass

    async def capture(self, meet_page: MeetPage) -> None:
        print("Listening for captions... (Ctrl+C to stop)")
        state = {}
        last_enable_try = 0.0
        last_call_check = time.monotonic()
        missed_call_checks = 0

        def flush(speaker: str) -> None:
            entry = state.get(speaker)
            if entry and not entry["printed"] and entry["text"]:
                self.emit(speaker, entry["text"])
                entry["printed"] = True

        while True:
            now = time.monotonic()

            try:
                blocks = await meet_page.page.evaluate(CAPTIONS_JS)
            except Exception:
                blocks = None

            if blocks is None:
                if now - last_enable_try > 10:
                    last_enable_try = now
                    await meet_page.enable_captions()
            else:
                current = set()

                for block in blocks:
                    speaker = block["speaker"]
                    text = block["text"]
                    current.add(speaker)
                    entry = state.get(speaker)

                    if entry is None:
                        state[speaker] = {
                            "text": text,
                            "changed": now,
                            "printed": False,
                        }
                        continue

                    if text != entry["text"]:
                        same_sentence = (
                            text.startswith(entry["text"][:15])
                            or entry["text"].startswith(text[:15])
                        )
                        if not same_sentence:
                            flush(speaker)
                            entry["printed"] = False

                        entry["text"] = text
                        entry["changed"] = now
                        if same_sentence:
                            entry["printed"] = False

                for speaker, entry in state.items():
                    if (
                        not entry["printed"]
                        and now - entry["changed"] >= CAPTION_SETTLE_SECONDS
                    ):
                        flush(speaker)

                for speaker in list(state):
                    if speaker not in current:
                        flush(speaker)
                        del state[speaker]

            if now - last_call_check >= 10:
                last_call_check = now
                if await meet_page.is_in_call():
                    missed_call_checks = 0
                else:
                    missed_call_checks += 1
                    if missed_call_checks >= 3:
                        for speaker in list(state):
                            flush(speaker)
                        print("Meeting ended or you were removed.")
                        return

            await asyncio.sleep(0.5)
