# Enterprise AI Customer Support Resolution Agent

Production-grade project foundation for an enterprise customer support resolution platform.

This repository is initialized as a monorepo with separate deployable services for the API backend, AI orchestration service, and React frontend. The scaffold intentionally contains no customer-support business logic, no database tables, no API routes, no authentication, and no AI workflow implementation.

## Architecture At A Glance

- `frontend`: React, TypeScript, Vite, Tailwind CSS.
- `backend`: FastAPI, Python 3.12, SQLAlchemy, Alembic.
- `ai-service`: FastAPI service boundary for LangGraph, LangChain, sentence transformers, Qdrant, Redis, and LLM providers.
- `postgres`: system of record for relational application data.
- `qdrant`: vector database for retrieval-augmented generation.
- `redis`: cache, short-lived state, and coordination primitives.
- `docker-compose.yml`: local service topology.
- `.github/workflows`: CI foundation.

## Repository Layout

```text
.
|-- .github/
|   `-- workflows/
|-- .vscode/
|-- ai-service/
|-- backend/
|-- docker/
|-- docs/
|-- frontend/
|-- infrastructure/
|-- tests/
|-- .editorconfig
|-- .env.example
|-- .gitignore
|-- .prettierignore
|-- .prettierrc.json
|-- docker-compose.yml
`-- README.md
```

See `docs/architecture/overview.md` for the full initial architecture notes.

## Local Setup

### Prerequisites

- Python 3.12
- Node.js 22 LTS
- Docker Desktop or compatible Docker engine
- PostgreSQL client tools, optional for direct database access

### Environment Files

Create local environment files from the templates:

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp ai-service/.env.example ai-service/.env
cp frontend/.env.example frontend/.env
```

### Run Infrastructure

```bash
docker compose up postgres redis qdrant
```

### Run Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On Windows PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Run AI Service

```bash
cd ai-service
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

### Run Frontend

```bash
cd frontend
npm install
npm run dev
```

### Run Everything With Docker Compose

```bash
docker compose up --build
```

## Quality Commands

Backend:

```bash
cd backend
ruff check .
mypy .
pytest
```

AI service:

```bash
cd ai-service
ruff check .
mypy .
pytest
```

Frontend:

```bash
cd frontend
npm run lint
npm run test
npm run build
```

## Current Scope

Included:

- Project structure
- Configuration files
- Dependency manifests
- Docker service topology
- CI workflow
- Environment templates
- Coding standards
- Architecture overview
- Naming conventions
- Minimal bootstraps and smoke tests

Excluded by design:

- Authentication
- API routes
- Database tables and ORM models
- Customer support workflows
- RAG implementation
- LangGraph agent logic
- Tool-calling logic
- Frontend pages

