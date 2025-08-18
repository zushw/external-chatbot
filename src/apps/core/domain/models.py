from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto
from typing import Optional, List

class MessageOrigin(Enum):
    """Defines the source of a message in the system"""
    CONTACT = auto()   # Message sent by a contact (e.g., customer via Telegram)
    AGENT = auto()     # Message sent by a support agent
    SYSTEM = auto()    # Automated system message

@dataclass
class User:
    """Represents a system user/agent with authentication capabilities"""
    id: Optional[int]  # None when not persisted
    uuid: str          # Universal unique identifier
    username: str      # Unique login identifier
    name: str          # Display name for UI
    password: str      # Hashed password (never store plain text)
    is_active: bool = True      # Soft delete flag
    created_at: datetime = datetime.now()  # Audit field

@dataclass
class Channel:
    """Communication channel (Telegram, WhatsApp, etc.)"""
    id: int
    uuid: str          # Unique channel identifier
    name: str          # Channel name (e.g., 'telegram', 'whatsapp')
    created_at: datetime = datetime.now()

@dataclass
class Contact:
    """Customer contact within a specific channel"""
    id: Optional[int]
    uuid: str          # Unique contact identifier
    external_id: str   # Channel-specific ID (e.g., Telegram chat_id)
    channel: Channel   # Source channel (composition)
    created_at: datetime = datetime.now()

@dataclass
class Message:
    """Core message entity with mandatory contact association"""
    id: Optional[int]
    uuid: str          # Unique message identifier
    body: str          # Message content
    contact: Contact   # Required contact association
    
    # Origin tracking with business rules:
    origin: MessageOrigin
    agent: Optional[User] = None  # Only populated for AGENT origin
    
    # Audit fields
    created_at: datetime = datetime.now()
    updated_at: Optional[datetime] = None  # For tracking edits

    def __post_init__(self):
        """Business rule validation"""
        if self.origin == MessageOrigin.AGENT and not self.agent:
            raise ValueError("Agent messages require agent association")
        if not self.body.strip():
            raise ValueError("Message body cannot be empty")

@dataclass
class AgentMessage:
    """Specialized message type for agent-originated communications"""
    base_message: Message  # Composition over inheritance
    agent: User
    
    def __post_init__(self):
        """Strong consistency validation"""
        if self.base_message.origin != MessageOrigin.AGENT:
            raise ValueError("AgentMessage requires AGENT origin")
        if self.base_message.agent != self.agent:
            raise ValueError("Agent reference mismatch")