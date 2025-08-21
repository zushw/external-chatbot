from __future__ import annotations
from datetime import datetime
from typing import Optional, Sequence, List, Protocol, TypedDict, cast

from apps.infra import models as orm 
from core.dto.message import (
    MessageListItem, MessagePage, Pagination,
    Direction, MsgStatus,
)

class MessageRowORM(Protocol):
    id: int
    contact_id: int          
    user_id: Optional[int]
    direction: str            
    status: str
    channel_message_id: Optional[str]
    body: str
    created_at: datetime


class SendMessageRequestPayload(TypedDict):
    contact_id: int
    body: str
    
def to_message_list_item(m: MessageRowORM) -> MessageListItem:
    return MessageListItem(
        id=int(m.id),
        contact_id=int(m.contact_id),
        user_id=(int(m.user_id) if m.user_id is not None else None),
        direction=cast(Direction, m.direction),
        status=cast(MsgStatus, m.status),
        channel_message_id=(str(m.channel_message_id) if m.channel_message_id else None),
        body=str(m.body),
        created_at=m.created_at,
    )

def make_message_page(
    items: Sequence[MessageRowORM], *, page: int, size: int, total: int, total_pages: int
) -> MessagePage:
    rows: List[MessageListItem] = [to_message_list_item(m) for m in items]
    return MessagePage(
        data=rows,
        pagination=Pagination(page=page, size=size, total_items=total, total_pages=total_pages),
    )
