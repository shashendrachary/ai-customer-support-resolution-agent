# Environment Strategy

## Local

Local development uses `.env` files and Docker Compose for PostgreSQL, Redis, and Qdrant.

## CI

CI installs dependencies and runs static checks, tests, and frontend builds. Service containers should be introduced when integration tests require real infrastructure.

## Production

Production deployments should inject configuration through the target platform's secret manager. Do not bake secrets into images or repository files.

## Required Secret Categories

- Database credentials
- Redis credentials where managed Redis requires them
- Qdrant credentials for managed deployments
- LLM provider API keys
- Ticketing system credentials
- Observability exporter credentials

