import logging
from pathlib import Path

from playwright.async_api import (
    async_playwright,
    Browser,
    BrowserContext,
    Page,
    Playwright,
)

from config_model import BrowserConfig

logger = logging.getLogger(__name__)

STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en'] });
window.chrome = { runtime: {} };
"""


class BrowserManager:
    def __init__(self, config: BrowserConfig):
        self.config = config
        self._pw: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self.page: Page | None = None

    @property
    def context(self) -> BrowserContext | None:
        return self._context

    async def start(self) -> Page:
        self._pw = await async_playwright().start()

        self._browser = await self._pw.chromium.launch(
            headless=self.config.headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-gpu",
                "--no-sandbox",
            ],
        )

        # 设备模拟：优先按名称查找，找不到则手动构造移动端参数
        try:
            devices = self._pw.devices
            device = devices.get(self.config.device)
        except Exception:
            device = None

        context_kwargs: dict = {}
        if device:
            context_kwargs.update(device)
            logger.info(f"使用 Playwright 设备描述: {self.config.device}")
        else:
            # 手动构造 iPhone 类参数
            context_kwargs.update({
                "viewport": {"width": 390, "height": 844},
                "user_agent": (
                    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                    "AppleWebKit/605.1.15 (KHTML, like Gecko) "
                    "Version/16.0 Mobile/15E148 Safari/604.1"
                ),
                "is_mobile": True,
                "has_touch": True,
                "device_scale_factor": 3,
            })
            logger.info(f"设备 '{self.config.device}' 未找到，使用手动构造参数")

        self._context = await self._browser.new_context(**context_kwargs)

        await self._context.add_init_script(STEALTH_JS)

        self.page = await self._context.new_page()

        if self.config.disable_images or self.config.disable_css:
            blocked_types = []
            if self.config.disable_images:
                blocked_types.extend(["image", "media"])
            if self.config.disable_css:
                blocked_types.extend(["stylesheet", "font"])

            async def block_resources(route):
                if route.request.resource_type in blocked_types:
                    await route.abort()
                else:
                    await route.continue_()

            await self.page.route("**/*", block_resources)

        logger.info(f"浏览器已启动 (设备: {self.config.device}, 无头: {self.config.headless})")
        return self.page

    async def close(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()
        logger.info("浏览器已关闭")
