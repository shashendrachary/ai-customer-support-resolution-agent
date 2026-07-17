# Backend Service

FastAPI application foundation for the enterprise customer support resolution platform.

This folder contains infrastructure code only: application factory, lifespan, settings, logging,
middleware, exception handling, response schemas, dependency wiring, and health checks. It does
not contain authentication, business APIs, database models, database tables, or AI logic.

## Database Foundation

The database layer is async-first and built on SQLModel, Async SQLAlchemy, PostgreSQL, and Alembic.
It provides:

- SQLModel base metadata for future models.
- Async database engine creation.
- Async session factory and FastAPI dependency.
- Database initialization helper for tests and local bootstrap scenarios.
- Database health check utility.
- Reusable UUID, timestamp, and soft-delete mixins.
- Generic async repository with create, read, update, delete, get-by-id, list, count, and pagination.
- Async Alembic migration environment with SQLModel autogeneration support.

No business models or tables are defined in this foundation.

## Authentication Foundation

The authentication module provides JWT-based authentication and role/permission authorization
infrastructure. It includes user, role, permission, user-role, and role-permission tables,
password hashing with Passlib bcrypt, access/refresh token creation, token validation, and
dependencies for current user, required role, and required permission checks.

Auth endpoints:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`

Auth environment variables:

```bash
JWT_SECRET_KEY=change-this-in-production
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=15
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7
```

Customer, ticket, AI, chat, RAG, memory, and dashboard behavior are intentionally excluded.

## Domain Model Foundation

The domain layer defines production-ready SQLModel entities, schemas, repositories, and database
migrations for the core business model. It includes:

- Customers
- Products
- Orders and order items
- Shipments
- Support tickets
- Conversations and messages
- Knowledge articles
- Attachments

The domain layer provides database schema and reusable persistence primitives only. CRUD APIs,
customer workflows, ticket workflows, AI, RAG, chat, and dashboard behavior are intentionally not
implemented here.

Database environment variables:

```bash
DATABASE_URL=postgresql+asyncpg://support_app:change-me@localhost:5432/support_resolution
DATABASE_ECHO=false
DATABASE_POOL_SIZE=10
```

## Run Locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Health Endpoints

- `GET /health`
- `GET /ready`
- `GET /live`
- `GET /api/v1/health`
- `GET /api/v1/ready`
- `GET /api/v1/live`

Each endpoint returns:

```json
{
  "status": "ok"
}
```

## Quality Checks

```bash
ruff check .
mypy .
pytest
```
