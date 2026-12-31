---
name: evoops-testing-quality
description: Plan or implement EvoOps automated tests, code-quality gates, integration and end-to-end tests, CI checks, regression coverage, and failure-path validation.
---

# EvoOps Testing and Quality Engineering

## Test strategy
- Derive tests from acceptance criteria and safety invariants in the implementation specification.
- Prefer fast unit tests for domain logic, integration tests for adapters/persistence, and a small number of end-to-end vertical-slice tests.
- Keep tests deterministic. Freeze time, seed randomness, and isolate external dependencies when appropriate.
- Use disposable databases and isolated cloud sandboxes; never point tests at production.
- Keep mock tests clearly distinct from real AWS/provider integration tests.

## Mandatory risk-based cases
- Authentication/authorization and project isolation.
- Invalid requests and invalid LLM structured output.
- Duplicate requests and idempotency.
- Workflow interruption, retry, timeout, and resume.
- Approval rejection and stale Terraform plan hash.
- Policy/security failure.
- Cost-estimation failure or stale billing data.
- Model unavailable and statistical fallback.
- Candidate deployment failure and guaranteed cleanup attempt.
- Failed cleanup and recovery escalation.
- Audit log completeness for allowed and denied actions.

## Quality gates
- Run formatter/linter and static type checks configured by the repository.
- Run unit tests and relevant integration tests.
- Validate migrations and API schemas.
- For Terraform changes, run fmt, validate, security scan, policy check, and plan review in a sandbox.
- Fail CI on test failures, lint/type errors, policy violations, or secret scanning findings.
- Do not reduce test coverage or weaken assertions merely to make CI pass. If a gate must change, explain and document why.

## Test design
- Assert externally observable behavior, not private implementation details.
- Include negative tests and boundary values.
- Avoid tests that merely mirror the implementation.
- Keep fixtures small and representative.
- Test concurrency and race conditions for state transitions, approvals, and duplicate workflow events.

## Completion report
List checks run with exact commands and outcomes, new test coverage, untested risks, and any checks skipped with reasons.
