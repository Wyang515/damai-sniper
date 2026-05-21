import asyncio
import logging

from playwright.async_api import Page

logger = logging.getLogger(__name__)


class OrderPage:
    """订单确认页 — 选择观演人并提交订单。"""

    def __init__(self, page: Page):
        self.page = page

    async def wait_loaded(self, timeout: int = 5000) -> None:
        """等待订单确认页加载完成。"""
        try:
            await self.page.wait_for_url(
                "**/buy.damai.cn/**", timeout=timeout
            )
        except Exception:
            await self.page.wait_for_selector(
                "#dmOrderSubmitBlock_DmOrderSubmitBlock", timeout=timeout
            )
        logger.info("订单确认页已加载")

    async def select_viewers(self, viewer_priority: list[int]) -> None:
        """按优先级选择观演人。"""
        try:
            viewer_block = self.page.locator(
                "#dmViewerBlock_DmViewerBlock > div:nth-child(2) > div > div"
            )
            await viewer_block.first.wait_for(timeout=5000)
            people = viewer_block.locator(":scope > div")
            count = await people.count()
            logger.info(f"检测到 {count} 个观演人")

            for idx in viewer_priority:
                if idx > count:
                    continue
                person = people.nth(idx - 1)
                await person.click()
                await asyncio.sleep(0.05)
                logger.info(f"已选择第 {idx} 个观演人")
        except Exception as e:
            logger.warning(f"选择观演人失败: {e}")

    async def submit_order(self) -> bool:
        """点击提交订单按钮。返回是否成功。"""
        # 主定位器：精确匹配 damaihelper 的 XPath 结构
        btn = self.page.locator(
            "#dmOrderSubmitBlock_DmOrderSubmitBlock "
            "> div:nth-child(2) > div > div:nth-child(2) > div:nth-child(3) > div:nth-child(2)"
        )
        try:
            await btn.first.click(timeout=5000)
            logger.info("已提交订单")
            return True
        except Exception:
            pass

        # 备选：通过按钮文字匹配
        for text in ["提交订单", "同意以下协议并提交订单", "确认"]:
            try:
                el = self.page.get_by_text(text, exact=True).first
                if await el.is_visible(timeout=1000):
                    await el.click()
                    logger.info(f"已通过文字匹配提交订单: {text}")
                    return True
            except Exception:
                continue

        # 兜底：查找任何可点击的提交类按钮
        submit_btns = self.page.locator("[class*='submit'], [class*='Submit']")
        if await submit_btns.count() > 0:
            await submit_btns.last.click()
            logger.info("已通过备选定位提交订单")
            return True

        logger.warning("未找到提交订单按钮")
        return False

    async def wait_payment_redirect(self, timeout: int = 15000) -> bool:
        """等待跳转到支付宝支付页面。"""
        try:
            await self.page.wait_for_url(
                "**/*alipay*",
                timeout=timeout,
            )
            logger.info("已跳转到支付页面")
            return True
        except Exception:
            title = await self.page.title()
            if "支付宝" in title:
                logger.info("检测到支付宝页面 (通过 title)")
                return True
            return False
