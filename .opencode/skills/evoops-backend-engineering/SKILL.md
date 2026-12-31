---
name: evoops-backend-engineering
description: Implement or review EvoOps Python backend features, FastAPI endpoints, Pydantic contracts, SQLAlchemy persistence, Alembic migrations, adapters, and API error handling. Use for backend/API/database tasks.
---

# EvoOps Backend Engineering

## Before coding
1. Inspect the existing package layout and conventions. Follow the implementation specification and existing code rather than inventing a parallel architecture.
2. Identify the API boundary, application use case, domain behavior, persistence adapter, and external adapter involved.
3. Confirm whether the task must work in mock mode and whether it changes a documented API or database contract.

## Design rules
- Keep FastAPI routers thin: parse/validate requests, invoke application services, map results to HTTP responses.
- Keep business rules out of route handlers and ORM models.
- Use Pydantic models for inbound/outbound contracts and validate model/LLM outputs before use.
- Use dependency injection for services, repositories, settings, and external adapters.
- Keep AWS, Terraform, Infracost, Prometheus, and LLM clients behind explicit interfaces/adapters.
- Use SQLAlchemy sessions with clear transaction boundaries. Do not commit from arbitrary lower-level helpers.
- Use Alembic for schema changes. Review generated migrations; never assume autogeneration is correct.
- Use pagination for potentially unbounded collections and stable ordering for event/history APIs.
- Make retries idempotent where possible; use idempotency keys for workflow-start or external side-effect endpoints when appropriate.
- Use UTC timestamps and explicit timezone semantics.
- Return consistent error schemas. Do not expose stack traces, SQL, secrets, or provider internals to API clients.

## Reliability and security
- Enforce project/tenant ownership on every read and write, not just at the UI layer.
- Validate path, query, body, and uploaded content at the boundary.
- Apply request limits/timeouts to external calls and bounded retries with backoff only for retryable errors.
- Do not log credentials, tokens, raw secrets, or unnecessary user payloads.
- Distinguish expected domain failures from unexpected exceptions.
- Avoid blocking I/O in async request handlers. Use async-compatible clients or explicitly isolate blocking operations.

## Required tests
- Unit-test application services and domain decisions.
- API-test status codes, validation errors, authorization, pagination, and response schemas.
- Test repository behavior and migrations against a real disposable PostgreSQL instance where practical.
- Test external adapters with deterministic fakes; separately test contract assumptions.
- Include negative tests for duplicate requests, missing projects, invalid state transitions, and provider timeouts.

## Completion report
State changed files, API/schema changes, migration requirements, tests run, and any behavior still mocked.
