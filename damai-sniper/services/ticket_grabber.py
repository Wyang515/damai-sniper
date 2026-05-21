import asyncio
import logging
import time
from pathlib import Path

from playwright.async_api import Page

from config_model import AppConfig
from core.browser import BrowserManager
from core.timer import precise_wait
from pages.login_page import LoginPage
from pages.detail_page import DetailPage, NotOnSaleError, SoldOutError
from pages.order_page import OrderPage
from services.cookie_manager import CookieManager
from services.captcha_solver import CaptchaSolver

logger = logging.getLogger("grabber")

LOG_DIR = Path(__file__).parent.parent / "logs"


class TicketGrabber:
    def __init__(self, config: AppConfig, ntp_offset: float = 0.0):
        self.config = config
        self.ntp_offset = ntp_offset
        self.browser_mgr = BrowserManager(config.browser)
        self.cookie_mgr = CookieManager()
        self.page: Page | None = None

    async def _screenshot(self, name: str) -> None:
        if not self.page:
            return
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        path = LOG_DIR / f"{name}.png"
        try:
            await self.page.screenshot(path=path)
            logger.info(f"截图已保存: {path}")
        except Exception:
            pass

    async def run(self) -> dict:
        start_time = time.time()
        try:
            self.page = await self.browser_mgr.start()

            if not await self._restore_or_login():
                await self._screenshot("login_failed")
                return {"success": False, "reason": "登录失败"}

            detail = DetailPage(self.page)
            await detail.goto(self.config.damai.target_url)

            await precise_wait(
                self.config.damai.sale_time,
                self.ntp_offset,
                lead_ms=500,
            )

            result = await self._grab_loop(detail)

            await self.cookie_mgr.save(self.browser_mgr.context)
            return result

        except Exception as e:
            logger.error(f"抢票过程异常: {e}", exc_info=True)
            await self._screenshot("crash")
            return {"success": False, "reason": str(e)}
        finally:
            elapsed = time.time() - start_time
            logger.info(f"总耗时: {elapsed:.1f}s")
            await self.browser_mgr.close()

    async def _restore_or_login(self) -> bool:
        ctx = self.browser_mgr.context
        if not ctx:
            return False

        loaded = await self.cookie_mgr.load(ctx)
        if not loaded:
            return await self._do_login()

        await self.page.goto(
            "https://www.damai.cn/", wait_until="domcontentloaded"
        )
        login_page = LoginPage(self.page)
        if await login_page.is_logged_in():
            logger.info("Cookie 有效，免登录")
            return True

        logger.info("Cookie 已过期，重新登录")
        self.cookie_mgr.clear()
        return await self._do_login()

    async def _do_login(self) -> bool:
        login_page = LoginPage(self.page)
        success = await login_page.wait_for_login()
        if success:
            ctx = self.browser_mgr.context
            if ctx:
                await self.cookie_mgr.save(ctx)
        return success

    async def _grab_loop(self, detail: DetailPage) -> dict:
        cfg = self.config.damai
        captcha = CaptchaSolver(self.page)

        for attempt in range(1, cfg.max_retries + 1):
            try:
                logger.info(f"[第 {attempt} 次尝试]")

                if await captcha.detect():
                    logger.warning("触发验证码，等待处理...")
                    await self._screenshot(f"captcha_{attempt}")
                    await captcha.handle()

                btn_text = await detail.click_buy_button()

                await detail.select_date(cfg.date_priority)

                if not await detail.select_session(cfg.session_priority):
                    raise Exception("所有场次均无票")

                if not await detail.select_price(cfg.price_priority):
                    raise Exception("所有票价档均缺货")

                await detail.set_ticket_num(cfg.ticket_num)

                submit_text = await detail.submit_selection()
                if not submit_text:
                    raise Exception("提交按钮文字为空")

                order = OrderPage(self.page)
                await order.wait_loaded(timeout=5000)
                await order.select_viewers(cfg.viewer_person)

                if not await order.submit_order():
                    await self._screenshot(f"submit_failed_{attempt}")
                    raise Exception("提交订单失败")

                if await order.wait_payment_redirect():
                    return {"success": True, "attempts": attempt}

                logger.warning("未跳转到支付页，重试")
                await detail.reload()

            except NotOnSaleError:
                if attempt % 20 == 0:
                    logger.info("尚未开售，继续等待...")
                await asyncio.sleep(0.5)

            except SoldOutError:
                logger.info("已缺货，持续捡漏...")
                await asyncio.sleep(cfg.retry_interval)

            except Exception as e:
                logger.warning(f"[尝试 {attempt}] {e}")
                await detail.reload()
                await asyncio.sleep(cfg.retry_interval)

        return {"success": False, "reason": "达到最大重试次数"}
