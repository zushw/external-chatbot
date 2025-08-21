from __future__ import annotations
import asyncio
from typing import Optional, Union
from telegram import Bot


class TelegramClientPTB:
    """PTB-based Telegram client. Implements ChannelClient.send_text."""
    def __init__(self, bot_token: str, *, timeout: float = 10.0):
        if not bot_token:
            raise ValueError("Empty bot_token.")
        self.bot = Bot(token=bot_token)

    async def _send_text_async(self, external_id: Union[str, int], text: str) -> str:
        msg = await self.bot.send_message(chat_id=external_id, text=text)
        return str(msg.message_id)

    def send_text(self, external_id: str, text: str) -> str:
        # Accept stored external_id as str; PTB tolerates int/string. Convert when possible.
        chat_id: Union[str, int] = int(external_id) if external_id.isdigit() else external_id
        return asyncio.run(self._send_text_async(chat_id, text))
