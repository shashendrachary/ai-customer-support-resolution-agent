"""Attachment management module."""

from app.attachments.models import Attachment
from app.attachments.router import router

__all__ = ["Attachment", "router"]
