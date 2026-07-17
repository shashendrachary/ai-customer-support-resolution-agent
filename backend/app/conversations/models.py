"""Conversation module model exports.

The canonical SQLModel table mappings live in the domain layer because those
tables participate in the wider customer and ticket schema. This module exports
the conversation-specific models and enums behind a conversation-module boundary.
"""

from app.domain.models import Conversation, ConversationStatus, Message, MessageType, SenderType

__all__ = [
    "Conversation",
    "ConversationStatus",
    "Message",
    "MessageType",
    "SenderType",
]
