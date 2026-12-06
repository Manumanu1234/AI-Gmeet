import asyncio
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from meet_bot import MeetBot


def handle_sigterm(signum, frame):
    raise KeyboardInterrupt


async def join_meeting():
    return await MeetBot().join()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass

    signal.signal(signal.SIGTERM, handle_sigterm)

    code = 0
    try:
        code = asyncio.run(join_meeting()) or 0
    except KeyboardInterrupt:
        print("\nAutomation stopped.")

    sys.exit(code)
