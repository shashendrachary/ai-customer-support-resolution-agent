"""Knowledge base model exports.

The canonical SQLModel table mapping lives in the domain layer because articles
are shared by attachments and future retrieval pipelines. This module exposes
the knowledge-base model through a bounded module API.
"""

from app.domain.models import KnowledgeArticle, KnowledgeArticleStatus

ArticleStatus = KnowledgeArticleStatus

__all__ = ["ArticleStatus", "KnowledgeArticle"]
