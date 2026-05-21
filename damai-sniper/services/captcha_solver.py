import logging

from playwright.async_api import Page

logger = logging.getLogger(__name__)


class CaptchaSolver:
    """大麦滑块验证码处理 (baxia)。

    策略分层：
    1. 预防 — stealth 脚本隐藏自动化特征（已在 browser.py 注入）
    2. 检测 — 识别验证码弹窗
    3. 兜底 — 通知用户人工处理
    """

    SLIDER_SELECTORS = [
        "#nc_1__scale_text",
        ".nc-container .nc-lang-cnt",
        ".baxia-dialog",
        "[class*='captcha']",
        "[class*='slider']",
    ]

    def __init__(self, page: Page):
        self.page = page
        self._detected = False

    async def detect(self) -> bool:
        """检测页面是否出现验证码。"""
        for sel in self.SLIDER_SELECTORS:
            try:
                el = self.page.locator(sel).first
                if await el.is_visible(timeout=500):
                    self._detected = True
                    logger.warning(f"检测到验证码弹窗: {sel}")
                    return True
            except Exception:
                continue
        return False

    async def handle(self) -> bool:
        """尝试处理验证码。当前为兜底策略：截图通知等待人工处理。"""
        if not self._detected:
            return True

        screenshot_path = "logs/captcha_screenshot.png"
        await self.page.screenshot(path=screenshot_path)
        logger.warning(f"验证码截图已保存: {screenshot_path}")
        logger.warning("请手动完成验证码验证...")

        try:
            await self.page.wait_for_url("**/www.damai.cn/**", timeout=120_000)
            self._detected = False
            return True
        except Exception:
            return False
