from __future__ import annotations

import yaml
from pathlib import Path
from pydantic import BaseModel, Field


class DamaiConfig(BaseModel):
    target_url: str
    sale_time: str
    date_priority: list[int] = [1]
    session_priority: list[int] = [1]
    price_priority: list[int] = [1]
    ticket_num: int = 1
    viewer_person: list[int] = [1]
    max_retries: int = 200
    retry_interval: float = 0.1


class BrowserConfig(BaseModel):
    headless: bool = False
    device: str = "iPhone 13 Pro"
    disable_images: bool = True
    disable_css: bool = True


class NtpConfig(BaseModel):
    servers: list[str] = ["ntp.aliyun.com", "ntp.tencent.com", "cn.ntp.org.cn"]
    samples: int = 5


class NotificationConfig(BaseModel):
    bark_key: str = ""
    serverchan_key: str = ""


class AppConfig(BaseModel):
    damai: DamaiConfig
    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    ntp: NtpConfig = Field(default_factory=NtpConfig)
    notification: NotificationConfig = Field(default_factory=NotificationConfig)


def load_config(path: str | Path = "config.yaml") -> AppConfig:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return AppConfig(**data)
