from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict

@dataclass
class User:
    id: Optional[int]
    uuid: str
    username: str
    name: str
    active: bool
    created_at: datetime

@dataclass
class Channel:
    id: Optional[int]
    uuid: str
    name: str
    settings: Dict
    created_at: datetime

@dataclass
class Contact:
    id: Optional[int]
    uuid: str
    channel_id: int
    external_id: str
    meta: Dict
    created_at: datetime

class MessageStatus:
    RECEIVED = "received"
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"

class MessageDirection:
    INBOUND = "inbound"
    OUTBOUND = "outbound"

@dataclass
class Message:
    id: Optional[int]
    uuid: str
    contact_id: int
    body: str
    direction: str  # see MessageDirection
    status: str     # see MessageStatus
    user_id: Optional[int]
    channel_message_id: Optional[str]
    attachments_count: int
    created_at: datetime

class WebhookEventStatus:
    NEW = "new"
    PROCESSED = "processed"
    ERROR = "error"

@dataclass
class WebhookEvent:
    id: Optional[int]
    channel_id: int
    external_event_id: str
    payload: Dict
    status: str      # see WebhookEventStatus
    received_at: datetime
    processed_at: Optional[datetime]
    error: Optional[str]

@dataclass
class OutboxEvent:
    id: Optional[int]
    event_type: str
    aggregate: str
    aggregate_id: int
    payload: Dict
    occurred_at: datetime
    processed_at: Optional[datetime]
    attempts: int
