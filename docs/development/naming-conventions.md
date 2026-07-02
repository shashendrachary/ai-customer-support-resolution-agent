# Naming Conventions

## Repository

- Directories use kebab-case for deployable packages, for example `ai-service`.
- Python packages use snake_case where importable module names are needed.
- TypeScript files use PascalCase for React components and camelCase for utilities.

## Backend

- Modules: `snake_case.py`.
- Classes: `PascalCase`.
- Functions and variables: `snake_case`.
- Environment variables: `UPPER_SNAKE_CASE`.
- Alembic revisions: descriptive snake_case suffixes.

## Frontend

- Components: `PascalCase.tsx`.
- Hooks: `useThing.ts`.
- Utility modules: `camelCase.ts`.
- Types and interfaces: `PascalCase`.
- CSS class composition should remain local until a design system is formalized.

## Infrastructure

- Docker service names use kebab-case.
- GitHub Actions workflow names use lowercase kebab-case.
- Secrets use `UPPER_SNAKE_CASE`.

