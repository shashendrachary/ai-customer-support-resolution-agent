# Architecture Overview

## Purpose

This repository is structured for an enterprise AI customer support resolution platform. The foundation separates product concerns into independently deployable services while keeping shared development, testing, and infrastructure assets in one monorepo.

## Service Boundaries

### Frontend

The frontend is a React and TypeScript application delivered by Vite. It will eventually host customer chat, voice entry points, agent-assist experiences, and an administrative dashboard. The current scaffold contains only the application shell.

### Backend

The backend is the primary application API boundary. It owns relational persistence, database migrations, external application integrations, ticketing lifecycle APIs, authentication integration, authorization policy enforcement, and audit-friendly operational behavior. No routes, models, or tables are included yet.

### AI Service

The AI service isolates model orchestration from the core backend. It is reserved for LangGraph workflows, RAG pipelines, conversation memory, model-provider adapters, and AI tool execution. NVIDIA Nemotron is represented as the initial provider choice through configuration only, and the folder structure keeps provider code swappable.

## Data Stores

- PostgreSQL: relational data and transactional system of record.
- Qdrant: vector indexes for retrieval-augmented generation.
- Redis: cache, coordination, rate-limit state, ephemeral memory, and background workflow support.

## Provider Strategy

LLM integration must be implemented behind an internal provider abstraction. The first configured provider is NVIDIA Nemotron, but business code should depend on internal interfaces rather than provider SDKs directly.

## Non-Goals For This Initialization

- No authentication.
- No API routes.
- No database schema.
- No AI graphs.
- No prompts.
- No RAG implementation.
- No frontend product pages.
- No ticketing workflow.

