from fastapi import APIRouter

from app.agents.router import router as agents_router
from app.ai.router import router as ai_router
from app.analytics.router import router as analytics_router
from app.api.v1.health import router as health_router
from app.attachments.router import router as attachments_router
from app.auth.router import router as auth_router
from app.conversations.router import router as conversations_router
from app.customers.router import router as customers_router
from app.knowledge_base.router import router as knowledge_base_router
from app.notifications.router import router as notifications_router
from app.search.router import router as search_router
from app.tickets.router import router as tickets_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(ai_router)
api_router.include_router(analytics_router)
api_router.include_router(agents_router)
api_router.include_router(customers_router)
api_router.include_router(tickets_router)
api_router.include_router(conversations_router)
api_router.include_router(knowledge_base_router)
api_router.include_router(attachments_router)
api_router.include_router(search_router)
api_router.include_router(notifications_router)
