"""Unified search schemas."""

from enum import StrEnum

from pydantic import BaseModel

from app.agents.schemas import AgentRead
from app.conversations.schemas import ConversationRead
from app.customers.schemas import CustomerRead
from app.knowledge_base.schemas import ArticleRead
from app.tickets.schemas import TicketRead


class SearchResource(StrEnum):
    """Supported unified search resource targets."""

    ALL = "all"
    CUSTOMERS = "customers"
    AGENTS = "agents"
    TICKETS = "tickets"
    CONVERSATIONS = "conversations"
    KNOWLEDGE = "knowledge"


class SearchResponse(BaseModel):
    """Unified search response.

    Only requested resource collections are populated by the API response.
    """

    customers: list[CustomerRead] | None = None
    agents: list[AgentRead] | None = None
    tickets: list[TicketRead] | None = None
    conversations: list[ConversationRead] | None = None
    knowledge_articles: list[ArticleRead] | None = None
