# EvoOps — Agent Engineering Contract

This file is the project-wide source of truth for coding-agent behavior. Read it before changing code. The detailed implementation specification (`EvoOps_Full_Implementation_Spec.md`) is authoritative for product scope, architecture, contracts, phases, and acceptance criteria.

## 1. Start every task safely
1. Inspect the repository, relevant modules, tests, configuration, and current git diff before editing.
2. Read the relevant sections of the implementation specification and relevant skill(s).
3. Summarize the intended change, files likely to change, assumptions, and risks before substantial edits.
4. Implement the smallest coherent increment. Do not rewrite unrelated modules or introduce speculative abstractions.
5. Run targeted tests and relevant quality checks; report exact commands and outcomes.
6. Update documentation and decision records when behavior, interfaces, architecture, or assumptions change.

## 2. Architecture principles
- Keep API, application/use-case, domain, infrastructure/adapters, and workflow orchestration responsibilities distinct.
- Keep LLM proposals separate from deterministic policy enforcement and execution.
- Use typed request/response contracts and validate all external and model-generated data.
- Prefer explicit interfaces and dependency injection; avoid hidden global state.
- Keep provider-specific AWS, Terraform, pricing, telemetry, and model integrations behind adapters.
- Preserve local Docker Compose and mock-mode operation without AWS credentials or an LLM API key.
- Do not add a technology or dependency unless the task requires it and its trade-offs are documented.

## 3. Safety and trust boundaries
- Treat user input, retrieved documents, telemetry labels, LLM output, and tool output as untrusted.
- Never allow an LLM to execute arbitrary shell commands, generate unrestricted production HCL, bypass policy checks, or approve its own actions.
- Use reviewed architecture profiles and allowlisted Terraform modules/templates.
- Real AWS apply/destroy and production-impacting actions require explicit human approval in the product workflow.
- Approval must be bound to the exact reviewed Terraform plan artifact/hash. A changed plan invalidates approval.
- Never use `terraform apply -auto-approve` or `terraform destroy -auto-approve`.
- Do not run destructive operations unless the user explicitly requests the action and the exact impact has been reviewed.
- Never expose, log, commit, or store secrets in source control, logs, traces, prompts, or test fixtures.
- Default to mock/local execution. Do not silently switch from mock to live AWS.

## 4. Engineering quality
- Use Python type hints and Pydantic validation at boundaries.
- Use structured, contextual logs; never log credentials or sensitive payloads.
- Handle expected failures explicitly; distinguish validation, policy, provider, timeout, and internal errors.
- Add tests for behavior, failure paths, authorization, and safety invariants—not only happy paths.
- Avoid broad exception swallowing, silent fallbacks, unbounded retries, and unbounded agent/tool loops.
- Pin or constrain dependencies consistently with the repository's package manager.
- Keep code readable and maintainable; comments explain why, not restate what the code does.

## 5. Testing and acceptance
- Run focused tests first, then the relevant full test suite.
- Validate API contracts, database migrations, workflow transitions, policy enforcement, and adapter behavior.
- Test mock and live-adapter boundaries independently.
- Test rejected approvals, stale plan hashes, failed applies, timeouts, cleanup failures, and rollback/recovery paths.
- Never claim a feature is integrated if it is mocked. Label mock, local, sandbox, and live behavior accurately.
- A task is not complete until tests/checks and remaining limitations are reported.

## 6. EvoOps product invariants
- The central contribution is evidence-driven infrastructure evolution: candidate changes are tested in an isolated environment with comparable workloads and evaluated against cost, performance, reliability, and security constraints before production approval.
- Anomaly detection, RAG, and Terraform generation are supporting capabilities, not the novelty claim by themselves.
- Compare ML models against simple threshold/rolling-statistical baselines. Do not assume ML is better.
- Distinguish estimated, forecast, and actual AWS costs. Billing data may be delayed.
- Terraform is not a universal transactional rollback mechanism. Preserve known-good configuration/state and define explicit recovery procedures; stateful data recovery needs separate backups.
- Every infrastructure action, approval, recommendation, experiment, and outcome must be auditable.
