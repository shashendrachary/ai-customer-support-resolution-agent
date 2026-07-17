"""Import all SQLModel table modules so metadata is fully populated."""

from app.auth import models as auth_models  # noqa: F401
from app.domain import models as domain_models  # noqa: F401

__all__ = ["auth_models", "domain_models"]
