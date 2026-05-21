import asyncio
import logging

from playwright.async_api import Page

logger = logging.getLogger(__name__)


class LoginPage:
    """大麦登录页操作。扫码登录后自动保存 Cookie。"""

    LOGIN_URL = "https://www.damai.cn/"

    def __init__(self, page: Page):
        self.page = page

    async def wait_for_login(self) -> bool:
        """打开大麦首页触发登录，等待用户扫码完成。"""
        await self.page.goto(self.LOGIN_URL, wait_until="domcontentloaded")
        logger.info("请在浏览器中扫码登录...")

        # 大麦登录走淘宝体系，登录页可能在 passport.damai.cn 或 login.taobao.com
        # 登录成功后会跳回 damai.cn 下的某个页面
        try:
            while True:
                await self.page.wait_for_url(
                    "**/*damai.cn/**", timeout=120_000
                )
                url = self.page.url
                # 排除仍在登录页的情况
                if "passport" not in url and "login" not in url:
                    logger.info("登录成功")
                    return True
                await asyncio.sleep(0.5)
        except Exception:
            logger.warning("登录超时")
            return False

    async def is_logged_in(self) -> bool:
        """检测当前页面是否处于登录状态。"""
        try:
            el = self.page.locator(".login-user").first
            text = await el.text_content(timeout=3000)
            return bool(text and text.strip())
        except Exception:
            return False
