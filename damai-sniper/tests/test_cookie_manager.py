import json
import pytest
from pathlib import Path
from unittest.mock import AsyncMock

from services.cookie_manager import CookieManager


@pytest.fixture
def tmp_cookie_dir(tmp_path):
    return tmp_path / "cookies"


@pytest.mark.asyncio
async def test_save_and_load(tmp_cookie_dir):
    mgr = CookieManager(tmp_cookie_dir)

    context = AsyncMock()
    context.cookies = AsyncMock(return_value=[
        {"name": "token", "value": "abc", "domain": ".damai.cn"},
        {"name": "other", "value": "xyz", "domain": ".example.com"},
    ])

    await mgr.save(context)

    assert mgr.cookie_file.exists()

    context2 = AsyncMock()
    await mgr.load(context2)

    context2.add_cookies.assert_called_once()
    saved = context2.add_cookies.call_args[0][0]
    assert len(saved) == 1
    assert saved[0]["name"] == "token"


@pytest.mark.asyncio
async def test_load_missing_file(tmp_cookie_dir):
    mgr = CookieManager(tmp_cookie_dir)
    context = AsyncMock()
    result = await mgr.load(context)
    assert result is False
