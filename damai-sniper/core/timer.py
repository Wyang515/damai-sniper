import asyncio
import time
import logging
from datetime import datetime

from core.ntp_sync import corrected_time

logger = logging.getLogger(__name__)


async def precise_wait(
    sale_time_str: str,
    ntp_offset: float = 0.0,
    lead_ms: int = 500,
) -> None:
    """两阶段精确等待开售时间。

    阶段 1 (>200ms 剩余): asyncio.sleep 粗等，CPU 友好
    阶段 2 (<200ms 剩余): 忙等循环，1ms 精度
    """
    sale_ts = datetime.strptime(sale_time_str, "%Y-%m-%d %H:%M:%S").timestamp()
    remaining = sale_ts - corrected_time(ntp_offset)

    if remaining <= 0:
        logger.info("开售时间已过，立即开始")
        return

    logger.info(f"等待开售: {sale_time_str} (还有 {remaining:.1f}s)")

    # 阶段 1: 提前 lead_ms 毫秒醒来做预热
    coarse_target = remaining - lead_ms / 1000
    if coarse_target > 0.2:
        await asyncio.sleep(coarse_target)

    # 阶段 2: 忙等直到开售
    while corrected_time(ntp_offset) < sale_ts:
        await asyncio.sleep(0.001)

    logger.info("=== 开售！===")
