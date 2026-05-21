import logging
from urllib.parse import quote

import aiohttp

logger = logging.getLogger(__name__)


async def send_bark(key: str, title: str, body: str) -> None:
    if not key:
        return
    url = f"https://api.day.app/{key}/{quote(title)}/{quote(body)}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 200:
                    logger.info("Bark 通知已发送")
    except Exception as e:
        logger.warning(f"Bark 通知失败: {e}")


async def send_serverchan(key: str, title: str, body: str) -> None:
    if not key:
        return
    try:
        url = f"https://sctapi.ftqq.com/{key}.send"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, data={"title": title, "desp": body}) as resp:
                if resp.status == 200:
                    logger.info("Server酱 通知已发送")
    except Exception as e:
        logger.warning(f"Server酱 通知失败: {e}")


async def notify(config: dict, title: str, body: str) -> None:
    await send_bark(config.get("bark_key", ""), title, body)
    await send_serverchan(config.get("serverchan_key", ""), title, body)
