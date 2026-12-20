import asyncio
import os
import tempfile
import wave
from collections.abc import Callable

from dotenv import load_dotenv

from caption_capture import CaptionCapture
from config import SARVAM_STT_MODEL, SAMPLE_RATE

load_dotenv()


class AiModule:
    def __init__(self):
        self.client = None
        self.transcript_callback: Callable[[str, int], None] | None = None
        self.speech_started_callback: Callable[[], int] | None = None

    def create_sarvam_client(self):
        api_key = os.environ.get("SARVAM_API_KEY")
        if not api_key:
            raise RuntimeError(
                "SARVAM_API_KEY is not set. Add your Sarvam API key to the "
                "environment before starting the bot."
            )

        try:
            from sarvamai import SarvamAI
        except ImportError as error:
            raise RuntimeError(
                "Sarvam SDK is missing. Install the project dependencies "
                "before starting the bot."
            ) from error

        print(f"Using Sarvam speech-to-text model '{SARVAM_STT_MODEL}'.")
        self.client = SarvamAI(api_subscription_key=api_key)
        return self.client

    def transcribe_segment(self, audio_bytes: bytes) -> str:
        if self.client is None:
            raise RuntimeError("Sarvam client has not been initialized.")

        with tempfile.NamedTemporaryFile(suffix=".wav") as audio_file:
            with wave.open(audio_file, "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(SAMPLE_RATE)
                wav_file.writeframes(audio_bytes)

            audio_file.seek(0)
            response = self.client.speech_to_text.transcribe(
                file=audio_file,
                model=SARVAM_STT_MODEL,
                mode="transcribe",
            )

        return response.transcript.strip()

    async def transcription_worker(self, queue: asyncio.Queue) -> None:
        loop = asyncio.get_running_loop()
        caption_capture = CaptionCapture()

        while True:
            audio_bytes, generation = await queue.get()
            text = ""
            try:
                text = await loop.run_in_executor(
                    None,
                    self.transcribe_segment,
                    audio_bytes,
                )
                if text:
                    caption_capture.emit("Remote", text)
            except Exception as error:
                print(f"Sarvam transcription error: {error}")
            finally:
                if self.transcript_callback is not None:
                    self.transcript_callback(text, generation)
                queue.task_done()
