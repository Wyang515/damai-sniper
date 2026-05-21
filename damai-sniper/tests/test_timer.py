import asyncio
from datetime import datetime, timedelta

import pytest

from core.timer import precise_wait


@pytest.mark.asyncio
async def test_precise_wait_immediate():
    """开售时间已过应立即返回。"""
    past = (datetime.now() - timedelta(seconds=10)).strftime("%Y-%m-%d %H:%M:%S")
    await precise_wait(past, ntp_offset=0.0)


@pytest.mark.asyncio
async def test_precise_wait_short():
    """等待极短时间后应正确返回。"""
    future = (datetime.now() + timedelta(seconds=0.3)).strftime("%Y-%m-%d %H:%M:%S")
    start = asyncio.get_event_loop().time()
    await precise_wait(future, ntp_offset=0.0, lead_ms=100)
    elapsed = asyncio.get_event_loop().time() - start
    assert elapsed >= 0.2
