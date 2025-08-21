from __future__ import annotations
from typing import TypedDict, cast
from typing import Optional
from core.dto.inbound import InboundText

class TelegramChat(TypedDict):
    id: int
    type: str

class TelegramMessage(TypedDict, total=False):
    message_id: int
    date: int
    chat: TelegramChat
    text: str
    caption: str

class TelegramUpdate(TypedDict, total=False):
    update_id: int
    message: TelegramMessage
    edited_message: TelegramMessage

def to_inbound_text(update: TelegramUpdate, *, channel_id: int) -> Optional[InboundText]:
    """
    Normalize a Telegram update into a canonical InboundText DTO.
    Returns None for non-text updates (ignored).
    """
    msg = update.get("message") or update.get("edited_message")
    if not msg:
        return None

    text = (msg.get("text") or msg.get("caption") or "").strip()
    if not text:
        return None

    chat = msg.get("chat") or {}
    external_id = str(chat.get("id") or "")
    dedup_key = str(update.get("update_id") or msg.get("message_id") or "")
    if not external_id or not dedup_key:
        # malformed; let the caller decide whether to 400 or ignore
        return None

    return InboundText(
        channel_id=int(channel_id),
        external_id=external_id,
        text=text,
        dedup_key=dedup_key,
        payload=cast(dict, update),
    )
