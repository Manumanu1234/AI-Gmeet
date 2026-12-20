import asyncio

from playwright.async_api import async_playwright

from ai_module.stt_voice import AiModule
from ai_module.tts_voice import TtsVoice
from audio_capture import AudioCapture
from caption_capture import CaptionCapture
from chrome_manager import ChromeManager
from config import (
    CDP_PORT,
    CDP_URL,
    ENABLE_CAPTIONS,
    ERROR_SHOT,
    JOIN_TIMEOUT_MS,
    MEET_URL,
    MICROPHONE_PERMISSION,
    MUTE_CAMERA,
    MUTE_MICROPHONE,
    PAGE_LOAD_TIMEOUT_MS,
    USE_VIRTUAL_MIC,
)
from meet_page import (
    CAMERA_OFF_BUTTON,
    CAMERA_ON_BUTTON,
    JOIN_BUTTON,
    MICROPHONE_OFF_BUTTON,
    MICROPHONE_ON_BUTTON,
    MeetPage,
)


class MeetBot:
    def __init__(self, meet_url=None, enable_speak_loop=True):
        self.meet_url = meet_url or MEET_URL
        self.enable_speak_loop = enable_speak_loop
        self.joined_event = asyncio.Event()
        self.chrome = ChromeManager(CDP_PORT)
        self.ai = AiModule()
        self.audio = AudioCapture()
        self.tts = TtsVoice(self.audio.run_cmd, lambda: self.ai.client)
        self.ai.speech_started_callback = self.tts.interrupt
        self.captions = CaptionCapture()
        self.chrome_process = None
        self.browser = None
        self.page = None
        self.meet_page = None
        self.watcher = None
        self.router = None
        self.tasks = []
        self.sink_module = None
        self.mic_modules = []

    async def watch_call(self) -> None:
        missed = 0
        while True:
            await asyncio.sleep(10)
            if await self.meet_page.is_in_call():
                missed = 0
            else:
                missed += 1
                if missed >= 3:
                    print("Meeting ended or you were removed.")
                    return

    async def leave_meeting(self) -> bool:
        if self.meet_page is None:
            return False
        left = await self.meet_page.leave_call()
        if left:
            print("Left Google Meet.")
        return left

    async def join(self) -> int:
        if "your-meeting-code" in self.meet_url:
            raise ValueError("Set your Google Meet URL.")

        exit_code = 0
        try:
            loop = asyncio.get_running_loop()
            await loop.run_in_executor(
                None,
                self.ai.create_sarvam_client,
            )
            self.sink_module = await self.audio.setup_sink()
            if USE_VIRTUAL_MIC:
                self.mic_modules = await self.tts.setup_virtual_mic()
            self.router = asyncio.create_task(
                self.audio.route_streams_to_sink()
            )
            self.chrome_process = await self.chrome.launch()

            async with async_playwright() as playwright:
                print("[4] Connecting Playwright through CDP...")
                self.browser = await playwright.chromium.connect_over_cdp(
                    CDP_URL
                )
                if not self.browser.contexts:
                    raise RuntimeError(
                        "No Chrome browser context found."
                    )

                context = self.browser.contexts[0]
                self.page = (
                    context.pages[0]
                    if context.pages
                    else await context.new_page()
                )
                self.meet_page = MeetPage(self.page)

                await self.page.set_viewport_size(
                    {"width": 1920, "height": 1080}
                )
                await context.grant_permissions(
                    [MICROPHONE_PERMISSION, "camera"],
                    origin="https://meet.google.com",
                )

                print("[6] Opening Google Meet...")
                await self.page.goto(
                    self.meet_url,
                    wait_until="domcontentloaded",
                    timeout=PAGE_LOAD_TIMEOUT_MS,
                )
                self.watcher = asyncio.create_task(
                    self.meet_page.popup_watcher()
                )

                print("[7] Waiting for Meet pre-join screen...")
                join_button = self.page.get_by_role(
                    "button",
                    name=JOIN_BUTTON,
                ).first
                await join_button.wait_for(
                    state="visible",
                    timeout=PAGE_LOAD_TIMEOUT_MS,
                )

                await self.page.wait_for_timeout(3_000)
                await self.meet_page.close_camera_prompt_if_present(
                    wait_ms=3_000
                )

                if MUTE_CAMERA:
                    print("[8] Muting camera...")
                    await self.meet_page.mute_prejoin_control(
                        "camera",
                        CAMERA_ON_BUTTON,
                        CAMERA_OFF_BUTTON,
                    )
                else:
                    print("[8] Leaving camera as is.")

                if MUTE_MICROPHONE:
                    print("[9] Muting microphone...")
                    await self.meet_page.mute_prejoin_control(
                        "microphone",
                        MICROPHONE_ON_BUTTON,
                        MICROPHONE_OFF_BUTTON,
                    )

                print("[10] Joining meeting...")
                await self.meet_page.close_camera_prompt_if_present()
                await join_button.click()

                print("[11] Checking meeting status...")
                failures = 0
                while True:
                    state = await self.meet_page.wait_for_call_state(
                        JOIN_TIMEOUT_MS if failures == 0 else 10_000
                    )
                    if state == "joined":
                        print("Meeting joined successfully!")
                        self.joined_event.set()
                        break
                    if state == "waiting":
                        failures = 0
                        print("Waiting for host admission...")
                        continue

                    failures += 1
                    print("Meeting state not detected yet...")
                    if failures >= 6:
                        raise RuntimeError(
                            "Could not join the meeting. "
                            "Check meet_error.png (you may need to sign in "
                            "once with HEADLESS = False)."
                        )

                await self.page.wait_for_timeout(2_000)
                self.tasks = [
                    asyncio.create_task(self.audio.capture(self.ai)),
                    asyncio.create_task(self.watch_call()),
                ]
                if USE_VIRTUAL_MIC and self.enable_speak_loop:
                    self.tasks.append(
                        asyncio.create_task(self.tts.speak_loop(self.page))
                    )

                if ENABLE_CAPTIONS:
                    if not await self.meet_page.enable_captions():
                        print("Could not turn captions on yet; will keep retrying.")
                    self.tasks.append(
                        asyncio.create_task(
                            self.captions.capture(self.meet_page)
                        )
                    )

                try:
                    done, _ = await asyncio.wait(
                        self.tasks,
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    for task in done:
                        if task.exception():
                            raise task.exception()
                finally:
                    await self.leave_meeting()

        except KeyboardInterrupt:
            print("\nAutomation stopped.")
        except Exception as error:
            print(f"Automation error: {error}")
            exit_code = 1
            try:
                if self.page is not None:
                    await self.page.screenshot(path=str(ERROR_SHOT))
                    print(f"Saved screenshot to {ERROR_SHOT}")
            except Exception:
                pass
        finally:
            for task in self.tasks:
                task.cancel()
            if self.watcher is not None:
                self.watcher.cancel()
            if self.router is not None:
                self.router.cancel()
            if self.sink_module:
                await self.audio.run_cmd(
                    "pactl",
                    "unload-module",
                    self.sink_module,
                )
            for module_id in reversed(self.mic_modules):
                await self.audio.run_cmd("pactl", "unload-module", module_id)
            print("Playwright automation stopped.")
            if self.chrome_process is not None:
                print("Chrome process was left running.")

        return exit_code
