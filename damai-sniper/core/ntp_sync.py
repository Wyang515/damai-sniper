import logging
import time
import ntplib

logger = logging.getLogger(__name__)

DEFAULT_SERVERS = [
    "ntp.aliyun.com",
    "ntp.tencent.com",
    "cn.ntp.org.cn",
]


def get_ntp_offset(
    servers: list[str] | None = None,
    samples: int = 5,
) -> float:
    """多 NTP 服务器采样取中位数，减少网络抖动误差。"""
    servers = servers or DEFAULT_SERVERS
    client = ntplib.NTPClient()
    offsets: list[float] = []
    for srv in servers:
        for _ in range(samples):
            try:
                resp = client.request(srv, version=3)
                offsets.append(resp.offset)
            except Exception:
                pass
        if len(offsets) >= samples:
            break
    if not offsets:
        raise RuntimeError("所有 NTP 服务器均不可达")
    offsets.sort()
    median = offsets[len(offsets) // 2]
    logger.info(
        f"NTP 采样 {len(offsets)} 次，"
        f"范围 {offsets[0]*1000:.1f}~{offsets[-1]*1000:.1f}ms，"
        f"中位数 {median*1000:.1f}ms"
    )
    return median


def corrected_time(ntp_offset: float) -> float:
    return time.time() + ntp_offset
