from pathlib import Path
import os


MEET_URL = os.getenv("MEET_URL", "https://meet.google.com/axd-icqw-ugj")
USER_DATA_DIR = Path.home() / ".meet-automation-chrome"
CDP_HOST = "127.0.0.1"
CDP_PORT = 9222
CDP_URL = f"http://{CDP_HOST}:{CDP_PORT}"
HEADLESS = True
WINDOW_SIZE = "1920,1080"
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
PAGE_LOAD_TIMEOUT_MS = 60_000
JOIN_TIMEOUT_MS = 30_000
MICROPHONE_PERMISSION = "microphone"
MUTE_CAMERA = True
MUTE_MICROPHONE = True
CAPTION_SETTLE_SECONDS = 1.5
ERROR_SHOT = Path(__file__).resolve().parent / "meet_error.png"
TRANSCRIPT_FILE = Path(__file__).resolve().parent / "meet_transcript.txt"
SINK_NAME = "meet_capture"
USE_VIRTUAL_MIC = True
MIC_SINK = "meet_mic"
MIC_SOURCE = "meet_mic_source"
SPEAK_ON_JOIN = "Hello, this is a test from the bot. Can you hear me?"
SPEAK_DELAY_SECONDS = 3
TTS_VOICE = "en-us"
TTS_SPEED = 150
SARVAM_TTS_MODEL = "bulbul:v4-flash"
SARVAM_TTS_SPEAKER = "ishita_en_customer"
SARVAM_TTS_LANGUAGE_CODE = "en-IN"
SARVAM_TTS_PACE = 1.05
SARVAM_TTS_PITCH = 0.15
SARVAM_TTS_LOUDNESS = 1.3
SARVAM_STT_MODEL = "saaras:v4"
SAMPLE_RATE = 16_000
FRAME_MS = 30
SPEECH_RMS_THRESHOLD = 300
SPEECH_START_FRAMES = 3
SILENCE_END_MS = 800
MIN_SEGMENT_MS = 250
MAX_SEGMENT_SECONDS = 20
PREROLL_FRAMES = 10
ENABLE_CAPTIONS = False
