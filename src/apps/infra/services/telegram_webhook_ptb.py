from __future__ import annotations
from typing import Dict, Any, Optional, List
import asyncio
from telegram import Bot

class TelegramWebhookError(Exception):
    """Raised when Telegram returns ok=False or request fails."""

# ---------- internal async helpers ----------
async def _set_webhook(bot: Bot, url: str, *, allowed_updates: Optional[List[str]] = None,
                       max_connections: int = 40, drop_pending_updates: bool = False) -> None:
    ok = await bot.set_webhook(
        url=url,
        allowed_updates=allowed_updates,
        max_connections=max_connections,
        drop_pending_updates=drop_pending_updates,
    )
    if not ok:
        raise TelegramWebhookError("set_webhook returned ok=False")

async def _delete_webhook(bot: Bot, *, drop_pending_updates: bool = True) -> None:
    ok = await bot.delete_webhook(drop_pending_updates=drop_pending_updates)
    if not ok:
        raise TelegramWebhookError("delete_webhook returned ok=False")

async def _get_me(bot: Bot) -> Dict[str, Any]:
    me = await bot.get_me()
    return {"id": me.id, "username": me.username, "name": me.full_name}

# ---------- sync wrappers (safe to call from mgmt commands) ----------
def set_webhook_sync(*, token: str, url: str,
                     allowed_updates: Optional[List[str]] = None,
                     max_connections: int = 40,
                     drop_pending_updates: bool = False) -> None:
    if not token:
        raise ValueError("token is empty")
    if not url:
        raise ValueError("url is empty")
    bot = Bot(token=token)
    asyncio.run(_set_webhook(bot, url,
                             allowed_updates=allowed_updates,
                             max_connections=max_connections,
                             drop_pending_updates=drop_pending_updates))

def delete_webhook_sync(*, token: str, drop_pending_updates: bool = True) -> None:
    if not token:
        raise ValueError("token is empty")
    bot = Bot(token=token)
    asyncio.run(_delete_webhook(bot, drop_pending_updates=drop_pending_updates))

def get_me_sync(*, token: str) -> Dict[str, Any]:
    if not token:
        raise ValueError("token is empty")
    bot = Bot(token=token)
    return asyncio.run(_get_me(bot))
