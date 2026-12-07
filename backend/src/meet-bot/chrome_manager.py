import asyncio
import os
import shutil
import urllib.request

from config import (
    CDP_URL,
    HEADLESS,
    MIC_SOURCE,
    SINK_NAME,
    USE_VIRTUAL_MIC,
    USER_AGENT,
    USER_DATA_DIR,
    WINDOW_SIZE,
)


class ChromeManager:
    def __init__(self, cdp_port: int):
        self.cdp_port = cdp_port
        self.cdp_url = f"http://127.0.0.1:{cdp_port}"

    def get_chrome_path(self) -> str:
        chrome_path = (
            shutil.which("google-chrome-stable")
            or shutil.which("google-chrome")
            or shutil.which("chromium")
            or shutil.which("chromium-browser")
        )
        if not chrome_path:
            raise FileNotFoundError(
                "Google Chrome not found. Install Google Chrome first."
            )
        return chrome_path

    def is_cdp_available(self) -> bool:
        try:
            with urllib.request.urlopen(
                f"{self.cdp_url}/json/version",
                timeout=2,
            ) as response:
                return response.status == 200
        except Exception:
            return False

    async def launch(self):
        print("[1] Checking Google Chrome...")
        chrome_path = self.get_chrome_path()
        USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

        if self.is_cdp_available():
            print(
                "[2] Existing Chrome CDP endpoint detected. "
                "(If it is a visible window, close it to run headless.)"
            )
            return None

        mode = "headless" if HEADLESS else "visible"
        print(f"[2] Launching {mode} Google Chrome...")

        chrome_args = [
            chrome_path,
            f"--remote-debugging-port={self.cdp_port}",
            "--remote-debugging-address=127.0.0.1",
            f"--user-data-dir={USER_DATA_DIR}",
            "--no-first-run",
            "--no-default-browser-check",
            f"--window-size={WINDOW_SIZE}",
            f"--user-agent={USER_AGENT}",
            "--disable-blink-features=AutomationControlled",
            "--use-fake-ui-for-media-stream",
            "--disable-dev-shm-usage",
            "--disable-gpu",
        ]

        if hasattr(os, "geteuid") and os.geteuid() == 0:
            chrome_args.append("--no-sandbox")
        if HEADLESS:
            chrome_args.append("--headless=new")

        if not USE_VIRTUAL_MIC:
            chrome_args.append("--use-fake-device-for-media-stream")

        chrome_env = {**os.environ, "PULSE_SINK": SINK_NAME}
        if USE_VIRTUAL_MIC:
            chrome_env["PULSE_SOURCE"] = MIC_SOURCE

        process = await asyncio.create_subprocess_exec(
            *chrome_args,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
            env=chrome_env,
        )

        for _ in range(30):
            if self.is_cdp_available():
                print("[3] Chrome CDP is ready.")
                return process
            if process.returncode is not None:
                raise RuntimeError(
                    "Chrome exited before CDP became available."
                )
            await asyncio.sleep(1)

        raise TimeoutError(
            "Chrome CDP endpoint did not become available."
        )
