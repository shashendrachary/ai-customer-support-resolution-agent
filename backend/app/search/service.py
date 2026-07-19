"""Unified search service."""

from collections.abc import Sequence
from typing import Any, cast

from sqlalchemy import String, or_
from sqlalchemy import cast as sa_cast
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement
from sqlmodel import select

from app.agents.models import SupportAgent
from app.agents.schemas import AgentRead
from app.conversations.models import Conversation
from app.conversations.schemas import ConversationRead
from app.customers.models import Customer
from app.customers.schemas import CustomerRead
from app.knowledge_base.repository import KnowledgeArticleRepository
from app.knowledge_base.schemas import ArticleRead
from app.search.schemas import SearchResource, SearchResponse
from app.tickets.models import SupportTicket
from app.tickets.schemas import TicketRead


class SearchService:
    """Application service for cross-resource keyword search."""

    def __init__(self, session: AsyncSession) -> None:
        """Initialize service dependencies."""
        self.session = session
        self.knowledge_repository = KnowledgeArticleRepository(session)

    async def search(
        self,
        *,
        query: str,
        resource: SearchResource,
        page: int,
        page_size: int,
    ) -> SearchResponse:
        """Search requested resources using case-insensitive keyword matching."""
        trimmed_query = query.strip()
        response = SearchResponse()

        if not trimmed_query:
            return self._empty_response_for(resource)

        if resource in {SearchResource.ALL, SearchResource.CUSTOMERS}:
            customers = await self._search_customers(trimmed_query, page=page, page_size=page_size)
            response.customers = [CustomerRead.model_validate(customer) for customer in customers]

        if resource in {SearchResource.ALL, SearchResource.AGENTS}:
            agents = await self._search_agents(trimmed_query, page=page, page_size=page_size)
            response.agents = [AgentRead.model_validate(agent) for agent in agents]

        if resource in {SearchResource.ALL, SearchResource.TICKETS}:
            tickets = await self._search_tickets(trimmed_query, page=page, page_size=page_size)
            response.tickets = [TicketRead.model_validate(ticket) for ticket in tickets]

        if resource in {SearchResource.ALL, SearchResource.CONVERSATIONS}:
            conversations = await self._search_conversations(
                trimmed_query,
                page=page,
                page_size=page_size,
            )
            response.conversations = [
                ConversationRead.model_validate(conversation) for conversation in conversations
            ]

        if resource in {SearchResource.ALL, SearchResource.KNOWLEDGE}:
            articles, _ = await self.knowledge_repository.search_articles(
                query=trimmed_query,
                page=page,
                page_size=page_size,
            )
            response.knowledge_articles = [
                ArticleRead.model_validate(article) for article in articles
            ]

        return response

    async def _search_customers(
        self,
        query: str,
        *,
        page: int,
        page_size: int,
    ) -> Sequence[Any]:
        """Search customers by name, email, phone, and customer identifier."""
        pattern = f"%{query}%"
        filters = [
            self._ilike(Customer.first_name, pattern),
            self._ilike(Customer.last_name, pattern),
            self._ilike(Customer.email, pattern),
            self._ilike(Customer.phone, pattern),
            self._ilike(Customer.customer_number, pattern),
            sa_cast(Customer.id, String).ilike(pattern),
        ]
        return await self._execute_search(
            model=Customer,
            filters=filters,
            order_column=Customer.created_at,
            page=page,
            page_size=page_size,
        )

    async def _search_agents(
        self,
        query: str,
        *,
        page: int,
        page_size: int,
    ) -> Sequence[Any]:
        """Search support agents by employee ID, name, email, and department."""
        pattern = f"%{query}%"
        filters = [
            self._ilike(SupportAgent.employee_id, pattern),
            self._ilike(SupportAgent.first_name, pattern),
            self._ilike(SupportAgent.last_name, pattern),
            self._ilike(SupportAgent.email, pattern),
            self._ilike(SupportAgent.department, pattern),
        ]
        return await self._execute_search(
            model=SupportAgent,
            filters=filters,
            order_column=SupportAgent.created_at,
            page=page,
            page_size=page_size,
        )

    async def _search_tickets(
        self,
        query: str,
        *,
        page: int,
        page_size: int,
    ) -> Sequence[Any]:
        """Search tickets by number, title, and description."""
        pattern = f"%{query}%"
        filters = [
            self._ilike(SupportTicket.ticket_number, pattern),
            self._ilike(SupportTicket.title, pattern),
            self._ilike(SupportTicket.description, pattern),
        ]
        return await self._execute_search(
            model=SupportTicket,
            filters=filters,
            order_column=SupportTicket.updated_at,
            page=page,
            page_size=page_size,
        )

    async def _search_conversations(
        self,
        query: str,
        *,
        page: int,
        page_size: int,
    ) -> Sequence[Any]:
        """Search conversations through their ticket subject fields."""
        pattern = f"%{query}%"
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size
        search_clause = or_(
            self._ilike(SupportTicket.ticket_number, pattern),
            self._ilike(SupportTicket.title, pattern),
            self._ilike(SupportTicket.description, pattern),
        )

        statement = (
            select(Conversation)
            .join(
                SupportTicket,
                cast(ColumnElement[bool], Conversation.ticket_id == SupportTicket.id),
            )
            .where(search_clause)
            .order_by(cast(ColumnElement[Any], Conversation.started_at).desc())
            .offset(offset)
            .limit(safe_page_size)
        )
        result = await self.session.execute(statement)
        return cast(Sequence[Any], result.scalars().all())

    async def _execute_search(
        self,
        *,
        model: Any,
        filters: list[ColumnElement[bool]],
        order_column: Any,
        page: int,
        page_size: int,
    ) -> Sequence[Any]:
        """Execute a paginated case-insensitive search statement."""
        safe_page = max(page, 1)
        safe_page_size = max(min(page_size, 100), 1)
        offset = (safe_page - 1) * safe_page_size
        statement = (
            select(model)
            .where(or_(*filters))
            .order_by(cast(ColumnElement[Any], order_column).desc())
            .offset(offset)
            .limit(safe_page_size)
        )
        result = await self.session.execute(statement)
        return cast(Sequence[Any], result.scalars().all())

    def _ilike(self, column: Any, pattern: str) -> ColumnElement[bool]:
        """Build a typed case-insensitive SQL filter."""
        return cast(ColumnElement[bool], cast(ColumnElement[str], column).ilike(pattern))

    def _empty_response_for(self, resource: SearchResource) -> SearchResponse:
        """Return empty lists for the requested resource targets."""
        if resource == SearchResource.ALL:
            return SearchResponse(
                customers=[],
                agents=[],
                tickets=[],
                conversations=[],
                knowledge_articles=[],
            )
        if resource == SearchResource.CUSTOMERS:
            return SearchResponse(customers=[])
        if resource == SearchResource.AGENTS:
            return SearchResponse(agents=[])
        if resource == SearchResource.TICKETS:
            return SearchResponse(tickets=[])
        if resource == SearchResource.CONVERSATIONS:
            return SearchResponse(conversations=[])
        return SearchResponse(knowledge_articles=[])
