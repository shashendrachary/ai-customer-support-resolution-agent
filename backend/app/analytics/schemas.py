"""Analytics API schemas."""

from uuid import UUID

from pydantic import BaseModel


class DashboardAnalytics(BaseModel):
    """Dashboard analytics summary."""

    total_customers: int
    total_agents: int
    total_tickets: int
    open_tickets: int
    closed_tickets: int
    resolved_tickets: int
    average_resolution_time_seconds: float | None
    average_first_response_time_seconds: float | None
    knowledge_articles: int
    active_conversations: int
    unread_notifications: int


class PeriodCount(BaseModel):
    """Count for a calendar period."""

    period: str
    count: int


class TicketAnalytics(BaseModel):
    """Ticket analytics response."""

    tickets_by_status: dict[str, int]
    tickets_by_priority: dict[str, int]
    tickets_by_category: dict[str, int]
    daily_ticket_creation: list[PeriodCount]
    monthly_ticket_creation: list[PeriodCount]


class CustomerAnalytics(BaseModel):
    """Customer analytics response."""

    new_customers: int
    active_customers: int
    blocked_customers: int


class AgentTicketCount(BaseModel):
    """Ticket count assigned to an agent."""

    agent_id: UUID
    employee_id: str
    name: str
    ticket_count: int


class AgentAnalytics(BaseModel):
    """Agent analytics response."""

    available_agents: int
    busy_agents: int
    tickets_per_agent: list[AgentTicketCount]
    average_workload: float


class ConversationAnalytics(BaseModel):
    """Conversation analytics response."""

    open_conversations: int
    closed_conversations: int
    average_messages: float
