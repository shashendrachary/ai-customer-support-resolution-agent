# Coding Standards

## General

- Keep service boundaries explicit.
- Prefer boring, observable, testable code over clever abstractions.
- Do not put provider-specific code in domain-facing modules.
- Keep configuration environment-driven.
- Treat logs, traces, and metrics as production features.
- Keep secrets out of source control.

## Python

- Use Python 3.12.
- Use type annotations for public functions and service boundaries.
- Use Pydantic settings for configuration.
- Use SQLAlchemy 2.x style APIs.
- Use Alembic for all schema changes once schemas exist.
- Use Ruff for linting and import ordering.
- Use MyPy for static type checks.

## TypeScript

- Use strict TypeScript.
- Keep shared UI components separate from feature-specific code.
- Keep API clients isolated under `src/lib` after API contracts exist.
- Prefer explicit domain types over broad `any`.
- Use Tailwind utility classes consistently with the design system once defined.

## Testing

- Unit tests live near each service in `tests/unit`.
- Integration tests live near each service in `tests/integration`.
- Cross-service tests live in root `tests`.
- Add tests with every behavior-bearing change.

