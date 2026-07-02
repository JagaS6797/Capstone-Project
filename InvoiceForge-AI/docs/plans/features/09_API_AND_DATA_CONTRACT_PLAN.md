# Feature Plan: API and Data Contract

## Covered Implemented Features
- Backend: F-13, F-14, F-15
- Frontend: F-18, F-19

## Goal
Keep frontend-backend integration stable through explicit contracts and environment-safe configuration.

## Current Implementation Snapshot
- Typed API client handles upload, list, detail, review, and file URL generation.
- Vite proxy routes /api to backend in development.
- Backend uses env-driven settings and async SQLAlchemy with Alembic migrations.
- Health endpoint exists for service checks.

## Plan Tasks
1. Contract management
- Publish versioned response examples for key endpoints.
- Add schema assertions in tests for API responses.

2. Environment consistency
- Align default frontend URL and proxy expectations by environment.
- Add startup checks for required env vars.

3. Migration safety
- Add migration smoke checks in CI.
- Document rollback commands for failed migration deploys.

## Acceptance Criteria
- Frontend types remain compatible with backend responses.
- Dev and docker environments run without manual API URL edits.
- Migration pipeline is repeatable and recoverable.

## Risks and Mitigations
- Risk: Silent API shape drift breaks UI at runtime.
- Mitigation: Add contract tests and explicit type-checked adapters.
