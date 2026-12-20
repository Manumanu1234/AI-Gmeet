import asyncio
import re

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError

from page_scripts import TOP_RIGHT_CLOSE_JS


JOIN_BUTTON = re.compile(r"^(join now|ask to join)", re.IGNORECASE)
CAMERA_ON_BUTTON = re.compile(r"turn off camera", re.IGNORECASE)
CAMERA_OFF_BUTTON = re.compile(r"turn on camera", re.IGNORECASE)
MICROPHONE_ON_BUTTON = re.compile(r"turn off microphone", re.IGNORECASE)
MICROPHONE_OFF_BUTTON = re.compile(r"turn on microphone", re.IGNORECASE)
IN_CALL_BUTTON = re.compile(r"leave call|end call", re.IGNORECASE)
CAPTIONS_ON_BUTTON = re.compile(r"turn on captions", re.IGNORECASE)
CAPTIONS_OFF_BUTTON = re.compile(r"turn off captions", re.IGNORECASE)
WAITING_TEXT = re.compile(
    r"asking to join|waiting for.*(let|admit)|you'll join.*lets you in",
    re.IGNORECASE,
)
CAMERA_PROMPT_TEXT = re.compile(
    r"do you want people to see you in the meeting",
    re.IGNORECASE,
)
POPUP_DISMISS_BUTTONS = (
    r"continue without",
    r"not now",
    r"no thanks",
    r"dismiss",
    r"^close$",
)


class MeetPage:
    def __init__(self, page: Page):
        self.page = page

    async def text(self) -> str:
        return await self.page.locator("body").inner_text()

    async def close_camera_prompt_if_present(self, wait_ms: int = 0) -> bool:
        prompt = self.page.get_by_text(CAMERA_PROMPT_TEXT).first
        try:
            await prompt.wait_for(state="visible", timeout=wait_ms or 300)
        except PlaywrightTimeoutError:
            return False

        clicked = False
        for pattern in POPUP_DISMISS_BUTTONS:
            button = self.page.get_by_role(
                "button",
                name=re.compile(pattern, re.IGNORECASE),
            ).first
            try:
                if await button.count() and await button.is_visible():
                    await button.click(timeout=2_000)
                    clicked = True
                    break
            except Exception:
                continue

        if not clicked:
            try:
                result = await prompt.evaluate(TOP_RIGHT_CLOSE_JS)
                if isinstance(result, dict) and "error" in result:
                    print(f"Popup close note: {result['error']}")
            except Exception as error:
                print(f"Popup close script failed: {error}")

        try:
            await prompt.wait_for(state="hidden", timeout=2_000)
        except PlaywrightTimeoutError:
            await self.page.keyboard.press("Escape")
            try:
                await prompt.wait_for(state="hidden", timeout=2_000)
            except PlaywrightTimeoutError:
                print("Warning: camera prompt may still be open.")
                return False

        print("Camera prompt dismissed.")
        return True

    async def popup_watcher(self) -> None:
        while True:
            try:
                await self.close_camera_prompt_if_present()
            except Exception:
                pass
            await asyncio.sleep(1)

    async def wait_for_call_state(self, timeout_ms: int) -> str:
        deadline = asyncio.get_running_loop().time() + timeout_ms / 1000

        while asyncio.get_running_loop().time() < deadline:
            if await self.page.get_by_role(
                "button",
                name=IN_CALL_BUTTON,
            ).count():
                return "joined"

            if WAITING_TEXT.search(await self.text()):
                return "waiting"

            await self.page.wait_for_timeout(1000)

        return "failed"

    async def mute_prejoin_control(
        self,
        device: str,
        active_button_name: re.Pattern,
        muted_button_name: re.Pattern,
    ) -> None:
        await self.close_camera_prompt_if_present()
        active_button = self.page.get_by_role(
            "button",
            name=active_button_name,
        )
        muted_button = self.page.get_by_role(
            "button",
            name=muted_button_name,
        )

        for _ in range(10):
            if await muted_button.count() and await muted_button.first.is_visible():
                print(f"{device.capitalize()} muted.")
                return

            if await active_button.count() and await active_button.first.is_visible():
                try:
                    await active_button.first.click(timeout=3_000)
                except PlaywrightTimeoutError:
                    await self.close_camera_prompt_if_present()

            await self.page.wait_for_timeout(500)

        if not await active_button.count():
            print(f"{device.capitalize()} control not found; assuming it is off.")
            return

        raise RuntimeError(
            f"Could not mute {device}; refusing to join."
        )

    async def is_in_call(self) -> bool:
        return bool(
            await self.page.get_by_role(
                "button",
                name=IN_CALL_BUTTON,
            ).count()
        )

    async def leave_call(self) -> bool:
        leave_button = self.page.get_by_role(
            "button",
            name=IN_CALL_BUTTON,
        ).first
        try:
            if not await leave_button.count():
                return False
            await leave_button.click(timeout=3_000)
        except Exception as error:
            print(f"Could not click the Meet leave button: {error}")
            return False

        for _ in range(10):
            if not await self.is_in_call():
                return True
            await self.page.wait_for_timeout(300)
        return not await self.is_in_call()

    async def enable_captions(self) -> bool:
        await self.page.mouse.move(600, 600)
        await self.page.wait_for_timeout(300)

        if await self.page.get_by_role(
            "button",
            name=CAPTIONS_OFF_BUTTON,
        ).count():
            return True

        button = self.page.get_by_role(
            "button",
            name=CAPTIONS_ON_BUTTON,
        ).first

        try:
            if await button.count():
                await button.click(timeout=3_000)
                print("Captions turned on.")
                return True
        except Exception:
            pass

        await self.page.keyboard.press("c")
        await self.page.wait_for_timeout(1000)

        if await self.page.get_by_role(
            "button",
            name=CAPTIONS_OFF_BUTTON,
        ).count():
            print("Captions turned on (keyboard shortcut).")
            return True

        return False
