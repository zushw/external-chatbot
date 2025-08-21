from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Optional, Dict, Literal, Any, cast
from django.utils.dateparse import parse_datetime

# ===== Public enums used across layers =====
Direction = Literal["inbound", "outbound"]
MsgStatus = Literal["received", "queued", "sent", "delivered", "failed"]
SortDir = Literal["asc", "desc"]
QueuedStatus = Literal["queued"]

# ===== Response DTOs =====
@dataclass(frozen=True)
class MessageListItem:
    id: int
    contact_id: int
    user_id: Optional[int]
    direction: Direction
    status: MsgStatus
    channel_message_id: Optional[str]
    body: str
    created_at: datetime  # normalized datetime

    @staticmethod
    def _to_dt(value: str) -> datetime:
        """Parse ISO 8601 to datetime; supports 'Z' and offsets."""
        dt = parse_datetime(value)
        if dt is None:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "MessageListItem":
        """Build from plain dict (framework-agnostic)."""
        return cls(
            id=int(d["id"]),
            contact_id=int(d["contact_id"]),
            user_id=(int(d["user_id"]) if d.get("user_id") is not None else None),
            direction=cast(Direction, d["direction"]),
            status=cast(MsgStatus, d["status"]),
            channel_message_id=cast(Optional[str], d.get("channel_message_id")),
            body=str(d["body"]),
            created_at=cls._to_dt(str(d["created_at"])),
        )

@dataclass(frozen=True)
class Pagination:
    page: int
    size: int
    total_pages: int
    total_items: int

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Pagination":
        return cls(
            page=int(d["page"]),
            size=int(d["size"]),
            total_pages=int(d["total_pages"]),
            total_items=int(d["total_items"]),
        )

@dataclass(frozen=True)
class MessagePage:
    data: List[MessageListItem]
    pagination: Pagination

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "MessagePage":
        rows = [MessageListItem.from_dict(r) for r in cast(List[Dict[str, Any]], d["data"])]
        pg = Pagination.from_dict(cast(Dict[str, Any], d["pagination"]))
        return cls(data=rows, pagination=pg)

# ===== Request DTOs (typed input after validation) =====
@dataclass(frozen=True)
class MessageSort:
    id: Optional[SortDir] = None
    created_at: Optional[SortDir] = None
    contact_id: Optional[SortDir] = None
    user_id: Optional[SortDir] = None
    status: Optional[SortDir] = None
    direction: Optional[SortDir] = None

    @classmethod
    def from_dict(cls, d: Optional[Dict[str, Any]]) -> "MessageSort":
        d = d or {}
        return cls(
            id=cast(Optional[SortDir], d.get("id")),
            created_at=cast(Optional[SortDir], d.get("created_at")),
            contact_id=cast(Optional[SortDir], d.get("contact_id")),
            user_id=cast(Optional[SortDir], d.get("user_id")),
            status=cast(Optional[SortDir], d.get("status")),
            direction=cast(Optional[SortDir], d.get("direction")),
        )

@dataclass(frozen=True)
class MessageFilters:
    contact_id: Optional[int] = None
    user_id: Optional[int] = None
    direction: Optional[Direction] = None
    status: Optional[MsgStatus] = None
    created_after: Optional[str] = None
    created_before: Optional[str] = None
    search: Optional[str] = None

    @classmethod
    def from_dict(cls, d: Optional[Dict[str, Any]]) -> "MessageFilters":
        d = d or {}
        return cls(
            contact_id=cast(Optional[int], d.get("contact_id")),
            user_id=cast(Optional[int], d.get("user_id")),
            direction=cast(Optional[Direction], d.get("direction")),
            status=cast(Optional[MsgStatus], d.get("status")),
            created_after=cast(Optional[str], d.get("created_after")),
            created_before=cast(Optional[str], d.get("created_before")),
            search=(str(d["search"]).strip() if d.get("search") is not None else None),
        )

@dataclass(frozen=True)
class MessageSearchQuery:
    page: int = 1
    size: int = 10
    sort: MessageSort = MessageSort()
    filters: MessageFilters = MessageFilters()

    @classmethod
    def from_validated(cls, vd: Dict[str, Any]) -> "MessageSearchQuery":
        """Build from a validated mapping (e.g., DRF serializer validated_data)."""
        return cls(
            page=int(vd.get("page", 1)),
            size=int(vd.get("size", 10)),
            sort=MessageSort.from_dict(cast(Optional[Dict[str, Any]], vd.get("sort"))),
            filters=MessageFilters.from_dict(cast(Optional[Dict[str, Any]], vd.get("filters"))),
        )

# ===== Other endpoint DTOs =====
@dataclass(frozen=True)
class SendMessageResponse:
    message_id: int
    status: QueuedStatus = "queued"
    
    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SendMessageResponse":
        return cls(
            message_id=int(d["message_id"]),
            status=cast(QueuedStatus, d.get("status", "queued")),
        )

# ===== Generic helper for views/tests =====
def as_payload(obj: MessagePage | SendMessageResponse) -> Dict[str, Any]:
    """Convert dataclass into a plain dict (framework-agnostic)."""
    return asdict(obj)
