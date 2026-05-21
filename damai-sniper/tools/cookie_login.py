#!/usr/bin/env python3
"""独立工具：打开浏览器获取大麦 Cookie（扫码登录）。"""
import asyncio
import logging

from config_model import BrowserConfig
from core.browser import BrowserManager
from pages.login_page import LoginPage
from services.cookie_manager import CookieManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("cookie_login")


async def main():
    config = BrowserConfig(headless=False)
    mgr = BrowserManager(config)
    page = await mgr.start()

    login = LoginPage(page)
    success = await login.wait_for_login()

    if success:
        cookie_mgr = CookieManager()
        await cookie_mgr.save(mgr._context)
        logger.info("Cookie 已保存，可关闭浏览器")
        await asyncio.sleep(3)
    else:
        logger.error("登录失败")

    await mgr.close()


if __name__ == "__main__":
    asyncio.run(main())
