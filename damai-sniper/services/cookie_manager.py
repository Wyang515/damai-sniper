import json
import logging
from pathlib import Path

from playwright.async_api import BrowserContext

logger = logging.getLogger(__name__)

COOKIE_DIR = Path(__file__).parent.parent / "cookies"


class CookieManager:
    """Cookie 持久化管理：保存、加载、验证。"""

    def __init__(self, cookie_dir: Path | str | None = None):
        self.cookie_dir = Path(cookie_dir) if cookie_dir else COOKIE_DIR
        self.cookie_file = self.cookie_dir / "damai_cookies.json"
        self.cookie_dir.mkdir(parents=True, exist_ok=True)

    async def save(self, context: BrowserContext) -> None:
        """从浏览器上下文保存所有 Cookie（含 taobao.com 等关联域）。"""
        cookies = await context.cookies()
        with open(self.cookie_file, "w", encoding="utf-8") as f:
            json.dump(cookies, f, ensure_ascii=False, indent=2)
        logger.info(f"已保存 {len(cookies)} 条 Cookie")

    async def load(self, context: BrowserContext) -> bool:
        """加载已保存的 Cookie 到浏览器上下文。返回是否成功。"""
        if not self.cookie_file.exists():
            logger.info("未找到 Cookie 文件，需要重新登录")
            return False

        try:
            with open(self.cookie_file, "r", encoding="utf-8") as f:
                cookies = json.load(f)

            for cookie in cookies:
                cookie.setdefault("path", "/")
                # 移除 Playwright 不兼容的字段
                cookie.pop("sameSite", None)
                cookie.pop("expires", None)
                cookie.pop("size", None)
                cookie.pop("session", None)

            await context.add_cookies(cookies)
            logger.info(f"已加载 {len(cookies)} 条 Cookie")
            return True
        except Exception as e:
            logger.warning(f"加载 Cookie 失败: {e}")
            return False

    def clear(self) -> None:
        """删除已保存的 Cookie 文件。"""
        if self.cookie_file.exists():
            self.cookie_file.unlink()
            logger.info("已清除 Cookie 文件")
