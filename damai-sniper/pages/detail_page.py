import asyncio
import logging

from playwright.async_api import Page, Locator

logger = logging.getLogger(__name__)


class DetailPage:
    """演出详情页 — 选票主战场。"""

    def __init__(self, page: Page):
        self.page = page

    async def goto(self, url: str) -> None:
        await self.page.goto(url, wait_until="domcontentloaded")
        await self.page.wait_for_selector("#app", timeout=15_000)
        logger.info("演出详情页已加载")

    async def reload(self) -> None:
        await self.page.reload(wait_until="domcontentloaded")
        try:
            await self.page.wait_for_selector("#app", timeout=5_000)
        except Exception:
            pass

    async def click_buy_button(self) -> str:
        """点击购买按钮，返回按钮文字。如果弹出选票弹窗则成功。"""
        buy_btn = self.page.locator(".buy__button").first
        text = (await buy_btn.text_content() or "").strip()
        logger.info(f"购买按钮文字: {text}")

        if "即将开抢" in text:
            raise NotOnSaleError("尚未开售")
        if "缺货" in text:
            raise SoldOutError("已缺货")

        await buy_btn.click()
        await self.page.wait_for_selector(".sku-pop-wrapper", timeout=3_000)
        return text

    async def select_date(self, priority: list[int]) -> None:
        """按优先级选择日期。"""
        try:
            cal = self.page.locator(".bui-dm-sku-calendar")
            if await cal.count() == 0:
                return
            days = cal.locator(".bui-calendar-day-box")
            for idx in priority:
                day = days.nth(idx - 1)
                if await day.count() > 0:
                    await day.click()
                    await asyncio.sleep(0.05)
                    logger.info(f"已选择第 {idx} 个日期")
                    return
        except Exception:
            logger.debug("无日期选择，跳过")

    async def select_session(self, priority: list[int]) -> bool:
        """按优先级选择场次，跳过标记为'无票'的选项。返回是否成功。"""
        session_card = self.page.locator(".sku-times-card")
        items = session_card.locator(".bui-dm-sku-card-item")
        for idx in priority:
            if idx > await items.count():
                continue
            item = items.nth(idx - 1)
            tag = item.locator(".item-tag")
            if await tag.count() > 0:
                tag_text = (await tag.text_content() or "").strip()
                if tag_text == "无票":
                    logger.debug(f"第 {idx} 场次无票，跳过")
                    continue
            await item.click()
            await asyncio.sleep(0.05)
            logger.info(f"已选择第 {idx} 个场次")
            return True
        logger.warning("所有场次均无票")
        return False

    async def select_price(self, priority: list[int]) -> bool:
        """按优先级选择票价档位，跳过有缺货标记的选项。返回是否成功。"""
        price_card = self.page.locator(".sku-tickets-card")
        items = price_card.locator(".bui-dm-sku-card-item")
        for idx in priority:
            if idx > await items.count():
                continue
            item = items.nth(idx - 1)
            tag = item.locator(".item-tag")
            if await tag.count() > 0:
                logger.debug(f"第 {idx} 票价档已缺货，跳过")
                continue
            await item.click()
            await asyncio.sleep(0.05)
            logger.info(f"已选择第 {idx} 个票价档")
            return True
        logger.warning("所有票价档均缺货")
        return False

    async def set_ticket_num(self, count: int) -> None:
        """设置购票数量。"""
        if count <= 1:
            return
        plus_btn = self.page.locator(".plus-enable").first
        if await plus_btn.count() > 0:
            for _ in range(count - 1):
                await plus_btn.click()
                await asyncio.sleep(0.02)
            logger.info(f"已设置购票数量: {count}")

    async def submit_selection(self) -> str:
        """点击提交选票按钮，返回按钮文字。"""
        btn = self.page.locator(".sku-footer-buy-button").first
        text = (await btn.text_content() or "").strip()
        await asyncio.sleep(0.1)
        await btn.click()
        logger.info(f"已点击提交按钮: {text}")
        return text


class NotOnSaleError(Exception):
    pass


class SoldOutError(Exception):
    pass
