#!/usr/bin/env python3
"""大麦网抢票脚本 — 入口"""
import asyncio
import logging
import sys

from config_model import load_config
from core.ntp_sync import get_ntp_offset
from services.ticket_grabber import TicketGrabber
from services.notification import notify

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("main")


async def main():
    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.yaml"
    config = load_config(config_path)

    # NTP 时间同步
    try:
        ntp_offset = get_ntp_offset(
            servers=config.ntp.servers,
            samples=config.ntp.samples,
        )
        logger.info(f"NTP 时间偏差: {ntp_offset*1000:.1f}ms")
    except Exception as e:
        logger.warning(f"NTP 同步失败，使用本地时间: {e}")
        ntp_offset = 0.0

    notify_config = config.notification.model_dump()
    grabber = TicketGrabber(config, ntp_offset)

    logger.info("=== 大麦抢票脚本启动 ===")
    logger.info(f"目标: {config.damai.target_url}")
    logger.info(f"开售时间: {config.damai.sale_time}")

    result = await grabber.run()

    if result.get("success"):
        msg = f"抢票成功！(共 {result.get('attempts', '?')} 次尝试)"
        logger.info(msg)
        await notify(notify_config, "抢票成功！", msg)
    else:
        msg = f"抢票失败: {result.get('reason', '未知原因')}"
        logger.info(msg)
        await notify(notify_config, "抢票失败", msg)


if __name__ == "__main__":
    asyncio.run(main())
