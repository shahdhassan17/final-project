# EvoOps — AI-Driven Cloud Infrastructure Engineering, Intelligence & Self-Evolution
## Implementation Specification for an AI Coding Agent

**Document type:** Engineering implementation specification  
**Project:** EvoOps  
**Target:** Five-person graduation-project team  
**Initial deployment target:** AWS  
**Primary languages:** Python, HCL (Terraform), SQL, YAML  
**Planning baseline:** 14 working days, treated as an aggressive MVP schedule  
**Status:** Implementation contract — adapt only through documented decisions

---

# 0. Instructions to the AI Coding Agent

You are implementing **EvoOps**, an AI-driven cloud infrastructure platform. This document is the source of truth for the MVP architecture, interfaces, workflows, safety constraints, and acceptance criteria.

## 0.1 How to work

1. Inspect the existing repository before changing anything. Preserve working code and conventions.
2. Implement in the phase order defined in this document. Do not skip the foundation, data contracts, or test harness.
3. Before implementing a phase, summarize the files to be created or changed and identify assumptions.
4. Implement small, testable increments. Run the relevant tests after each increment.
5. Do not silently invent APIs, environment variables, database fields, or infrastructure behavior. If a decision is missing, use the defaults in this document and record the decision in `docs/decisions/`.
6. Never claim an integration works if it is only mocked. Clearly label mock, local, sandbox, and live implementations.
7. Do not deploy, destroy, or modify real AWS resources without an explicit human action in the product workflow and valid credentials.
8. Never print, commit, or persist secrets. Use environment variables or a secrets manager.
9. Prefer deterministic tools for security, policy, cost, Terraform validation, and deployment. LLM output must never bypass these controls.
10. Keep the project runnable locally with Docker Compose even when AWS credentials or an LLM API key are unavailable.

## 0.2 Definition of the product

EvoOps manages an infrastructure lifecycle:

1. Collect application and workload requirements.
2. Propose a suitable AWS architecture from a controlled catalogue.
3. Generate Terraform configuration from reviewed templates/modules.
4. Estimate infrastructure cost.
5. Validate Terraform and security policies.
6. Present a plan for human approval.
7. Deploy approved infrastructure.
8. Monitor application and infrastructure behavior and track cost.
9. Detect abnormal conditions.
10. Retrieve relevant incidents and experiment outcomes from **OpsMemory**.
11. Propose evidence-based infrastructure changes.
12. Test candidate changes in an isolated environment using repeatable workloads.
13. Compare cost, performance, reliability, and security constraints.
14. Require human approval before production adoption.
15. Apply the exact approved plan, monitor it, restore the previous known-good configuration if required, and store the outcome.

## 0.3 Central project contribution

The main contribution is **evidence-driven infrastructure evolution**: optimization candidates are not sent directly to production. EvoOps validates them, tests them in an isolated environment, replays comparable workloads, and evaluates measured outcomes against hard SLO and security constraints before requesting approval.

Anomaly detection, RAG, and Terraform generation are supporting capabilities, not the sole novelty claim.

---

# 1. MVP Scope and Non-Goals

## 1.1 Required MVP capabilities

The MVP must deliver one coherent vertical slice:

- One AWS region, configurable by environment.
- One demo application.
- A small, explicit catalogue of supported architectures.
- Terraform modules for the supported architecture options.
- Requirements intake and schema validation.
- Architecture planning with structured output.
- Terraform variable/configuration generation from approved templates.
- Terraform formatting, validation, planning, and security scanning.
- Infrastructure cost estimation using Infracost.
- Human approval before `terraform apply`.
- A working AWS sandbox deployment.
- Prometheus/Grafana monitoring and Locust load generation.
- A telemetry feature pipeline and one anomaly detector.
- A simple baseline detector for comparison.
- Actual AWS cost ingestion if account access and billing data are available; otherwise a clearly labelled mock/sample adapter.
- OpsMemory with structured incident/experiment storage and retrieval.
- At least two optimization actions: `resize` and `scale_up`; plus `no_action`.
- Isolated candidate evaluation using the same workload profile as baseline.
- Human-approved deployment of the selected candidate.
- A documented and tested recovery/rollback procedure.
- Audit trail for every workflow and infrastructure action.

## 1.2 Explicit non-goals for the MVP

Do not implement these unless the core acceptance criteria are already met:

- Multi-cloud support.
- Arbitrary unrestricted Terraform generation.
- Autonomous production changes.
- Kubernetes cluster provisioning or complex Kubernetes orchestration.
- Reinforcement learning.
- A general-purpose autonomous agent swarm.
- Full Slack, PagerDuty, Jira, or enterprise ITSM integration.
- Complex service mesh, multi-region, or active-active architectures.
- Automatic database schema/data rollback.
- Claims of guaranteed cost savings or guaranteed root-cause identification.

## 1.3 Supported initial architecture catalogue

Implement only a limited set of reviewed architecture profiles. The exact catalogue can be extended later.

**Profile A — Small web application**
- One application EC2 instance.
- Security group exposing only required ports.
- Application process/container.
- Monitoring agent/exporter.
- Optional Elastic IP only if required by the demo design.
- No database in the first profile unless the team explicitly needs persistence.

**Profile B — Web application with managed database**
- Application EC2 instance.
- RDS instance in private networking where feasible.
- Security groups with narrowly scoped application-to-database access.
- Avoid NAT Gateway unless a real requirement justifies it because it has fixed and data-processing cost.

**Profile C — Horizontally scalable application (stretch)**
- Application instances behind a load balancer.
- Auto Scaling Group.
- Health checks and scaling policies.
- Only implement after Profile A is stable.

Use a catalogue of profiles and parameterized Terraform modules. The LLM may select and configure a profile but must not invent arbitrary resource types or bypass policy checks.

---

# 2. System Architecture

## 2.1 Logical components

| Component | Responsibility | Suggested implementation |
|---|---|---|
| API/backend | Projects, requirements, workflow execution, approvals, status, audit APIs | FastAPI, Pydantic |
| Workflow orchestrator | Coordinates planning, generation, validation, cost, approval, deployment, and decision steps | LangGraph |
| Architecture planner | Converts requirements into a structured architecture proposal | LLM + Pydantic validation + catalogue |
| IaC generator | Maps a selected profile to Terraform module inputs/files | Python template/config generator |
| IaC validation | Format, validate, security and policy checks | Terraform CLI, Checkov, OPA/Conftest |
| Cost estimator | Estimates planned infrastructure cost | Infracost; AWS Pricing API where useful |
| Deployment runner | Executes approved Terraform plan | Controlled subprocess runner |
| Telemetry collector | Scrapes app and host metrics | Prometheus, exporters |
| Load generator | Creates repeatable traffic patterns | Locust |
| ML service | Features, anomaly model, predictions, evaluation | scikit-learn, MLflow, FastAPI |
| Decision engine | Selects candidate action using evidence and constraints | Rules + LLM explanation |
| OpsMemory | Stores incidents, recommendations, experiments and outcomes | PostgreSQL; pgvector optional |
| Experiment runner | Creates candidate environment, replays workload, compares results, cleans up | Python + Terraform + Locust |
| Dashboard | Operational and project status visualization | Grafana plus backend UI/API |

## 2.2 High-level data flow

```text
User
 |
 v
FastAPI API ---- PostgreSQL (projects, requirements, runs, approvals, audit)
 |
 v
LangGraph workflow
 |-- Requirements validation
 |-- Architecture planner
 |-- Terraform configuration generator
 |-- Terraform fmt/validate
 |-- Security/policy validation
 |-- Infracost estimate
 |-- Terraform plan
 |
 v
Human approval
 |
 v
Terraform deployment runner ---- AWS sandbox
 |
 +---- Prometheus <---- demo app / exporters
 |         |
 |         +---- ML feature pipeline ---- anomaly model
 |
 +---- AWS billing adapter ---- actual cost records
 |
 v
Decision engine <---- OpsMemory retrieval
 |
 v
Optimization candidate
 |
 v
Isolated experiment runner
 |-- Candidate Terraform plan/apply
 |-- Locust workload replay
 |-- Metrics and cost capture
 |-- SLO/security checks
 |-- Candidate comparison
 |-- Cleanup
 |
 v
Human approval
 |
 v
Apply exact approved production plan
 |
 v
Post-deployment monitoring, recovery, audit, OpsMemory update
```

## 2.3 Trust boundaries

- The LLM is an untrusted proposal generator.
- Terraform, security policy tools, cost tools, approval state, and deployment runner are authoritative for their respective actions.
- User-supplied requirements and retrieved documents are untrusted input.
- Never execute shell commands, Terraform, or arbitrary code generated directly by an LLM.
- The backend must construct allowlisted commands and arguments.
- All deployment actions must be linked to a user, execution ID, infrastructure version, and approved plan hash.

---

# 3. Repository Structure

Use this structure unless the existing repository has a strong reason to differ.

```text
evoops/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── projects.py
│   │   │   ├── requirements.py
│   │   │   ├── executions.py
│   │   │   ├── approvals.py
│   │   │   ├── recommendations.py
│   │   │   ├── experiments.py
│   │   │   └── health.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── logging.py
│   │   │   ├── security.py
│   │   │   └── errors.py
│   │   ├── db/
│   │   │   ├── models.py
│   │   │   ├── session.py
│   │   │   └── migrations/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── workflows/
│   │   └── integrations/
│   ├── tests/
│   └── Dockerfile
├── agents/
│   ├── planner.py
│   ├── generator.py
│   ├── decision.py
│   ├── prompts/
│   └── schemas/
├── ml/
│   ├── data/
│   ├── features/
│   ├── training/
│   ├── evaluation/
│   ├── serving/
│   └── tests/
├── infra/
│   ├── modules/
│   │   ├── network/
│   │   ├── app_ec2/
│   │   ├── monitoring/
│   │   └── database/
│   ├── environments/
│   │   ├── dev/
│   │   ├── staging/
│   │   └── experiment/
│   ├── policies/
│   └── generated/
├── monitoring/
│   ├── prometheus/
│   ├── grafana/
│   │   └── dashboards/
│   └── alerts/
├── experiments/
│   ├── runner/
│   ├── scenarios/
│   ├── reports/
│   └── tests/
├── memory/
│   ├── schemas/
│   ├── retrieval/
│   └── ingestion/
├── demo-app/
│   ├── app/
│   ├── tests/
│   └── Dockerfile
├── scripts/
├── docs/
│   ├── architecture/
│   ├── decisions/
│   ├── runbooks/
│   └── api/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Makefile
└── README.md
```

Generated Terraform must be written under a per-project/per-execution working directory, not into shared module source. Example:

```text
infra/generated/{project_id}/{execution_id}/
```

Do not overwrite a previous execution's configuration or plan.

---

# 4. Development Environment and Configuration

## 4.1 Local services

Docker Compose should start:

- `api`: FastAPI.
- `postgres`: PostgreSQL.
- `demo-app`: demo workload application.
- `prometheus`: Prometheus.
- `grafana`: Grafana.
- Optional `mlflow`: experiment tracking.
- Optional `worker`: background workflow/experiment execution if needed.

Local mode must not require AWS credentials or an LLM key. Provide mock adapters for AWS, LLM, billing, and Terraform execution where necessary.

## 4.2 Environment variables

Create `.env.example` with descriptions and safe placeholders. At minimum:

```dotenv
APP_ENV=local
APP_HOST=0.0.0.0
APP_PORT=8000
DATABASE_URL=postgresql+psycopg://evoops:evoops@postgres:5432/evoops

AWS_REGION=eu-north-1
AWS_PROFILE=
AWS_ACCOUNT_ID=
AWS_ASSUME_ROLE_ARN=
AWS_USE_MOCK=true

TERRAFORM_VERSION=1.x
TERRAFORM_WORKDIR=/workspace/infra/generated
TERRAFORM_AUTO_APPROVE=false

INFRACOST_API_KEY=
INFRACOST_CURRENCY=USD

LLM_PROVIDER=mock
LLM_API_KEY=
LLM_MODEL=

PROMETHEUS_URL=http://prometheus:9090
GRAFANA_URL=http://grafana:3000

MLFLOW_TRACKING_URI=http://mlflow:5000
ML_MODEL_PATH=/workspace/ml/artifacts/model.joblib

BILLING_SOURCE=mock
COST_EXPLORER_LOOKBACK_DAYS=30

EXPERIMENT_NAMESPACE=evoops-experiments
EXPERIMENT_MAX_DURATION_MINUTES=30
EXPERIMENT_AUTO_CLEANUP=true
```

Never commit `.env`, cloud credentials, Terraform state, plan files containing secrets, or model/data artifacts unless intentionally versioned and reviewed.

## 4.3 Developer commands

Provide a Makefile with commands equivalent to:

```bash
make up
make down
make logs
make test
make lint
make format
make migrate
make seed
make train
make evaluate
make demo
```

Commands must be documented in README.

---

# 5. Core Data Model

Use PostgreSQL and migrations (Alembic recommended). Use UUID primary keys and UTC timestamps. Store JSONB for versioned structured payloads where appropriate.

## 5.1 Required entities

### `projects`
- `id`: UUID, primary key
- `name`: string, required
- `description`: text, optional
- `cloud_provider`: string, default `aws`
- `region`: string
- `created_at`, `updated_at`

### `requirements`
- `id`: UUID
- `project_id`: FK
- `version`: integer
- `application_type`: enum/string
- `expected_users`: integer
- `expected_requests_per_second`: numeric
- `traffic_pattern`: enum (`steady`, `bursty`, `seasonal`, `unknown`)
- `availability_target`: numeric percentage
- `latency_p95_target_ms`: integer
- `monthly_budget`: numeric
- `data_storage_gb`: numeric
- `database_required`: boolean
- `compliance_constraints`: JSONB/list
- `other_constraints`: JSONB
- `created_at`

### `architectures`
- `id`: UUID
- `project_id`: FK
- `requirements_id`: FK
- `profile_id`: string from allowlisted catalogue
- `proposal`: JSONB
- `rationale`: text
- `estimated_monthly_cost`: numeric nullable
- `status`: (`draft`, `validated`, `selected`, `rejected`)
- `created_at`

### `executions`
- `id`: UUID
- `project_id`: FK
- `requirements_id`: FK nullable
- `workflow_type`: (`provision`, `optimize`, `experiment`)
- `status`: (`queued`, `running`, `waiting_approval`, `succeeded`, `failed`, `cancelled`)
- `current_step`: string
- `input_payload`: JSONB
- `result_payload`: JSONB
- `error_code`: string nullable
- `error_message`: text nullable
- `started_at`, `completed_at`, `created_at`

### `infrastructure_versions`
- `id`: UUID
- `project_id`: FK
- `execution_id`: FK
- `version_number`: integer
- `terraform_source_path`: string
- `terraform_plan_path`: string nullable
- `plan_hash`: string nullable
- `git_commit_sha`: string nullable
- `resource_inventory`: JSONB
- `estimated_monthly_cost`: numeric nullable
- `status`: (`planned`, `approved`, `applied`, `failed`, `superseded`)
- `created_at`

### `approvals`
- `id`: UUID
- `execution_id`: FK
- `infrastructure_version_id`: FK nullable
- `approval_type`: (`initial_deployment`, `optimization_deployment`)
- `status`: (`pending`, `approved`, `rejected`, `expired`)
- `requested_by`: string
- `reviewed_by`: string nullable
- `comment`: text nullable
- `plan_hash`: string
- `created_at`, `reviewed_at`

### `telemetry_samples` (optional for MVP if raw data remains in Prometheus)
- `id`: UUID
- `project_id`: FK
- `timestamp`: timestamp
- `metric_name`: string
- `value`: numeric
- `labels`: JSONB

### `anomaly_events`
- `id`: UUID
- `project_id`: FK
- `detector_name`: string
- `model_version`: string nullable
- `timestamp`: timestamp
- `severity`: (`info`, `warning`, `critical`)
- `features`: JSONB
- `score`: numeric
- `description`: text
- `status`: (`new`, `acknowledged`, `resolved`, `false_positive`)

### `recommendations`
- `id`: UUID
- `project_id`: FK
- `execution_id`: FK nullable
- `anomaly_event_id`: FK nullable
- `action`: (`resize`, `scale_up`, `no_action`)
- `evidence`: JSONB
- `expected_cost_delta`: numeric nullable
- `expected_performance_delta`: JSONB
- `risk_level`: string
- `rationale`: text
- `status`: (`proposed`, `experimenting`, `validated`, `rejected`, `approved`, `deployed`)
- `created_at`

### `experiments`
- `id`: UUID
- `recommendation_id`: FK
- `baseline_version_id`: FK
- `candidate_version_id`: FK nullable
- `status`: (`queued`, `running`, `passed`, `failed`, `cleaning`, `cleaned`, `error`)
- `scenario_id`: string
- `configuration`: JSONB
- `baseline_metrics`: JSONB nullable
- `candidate_metrics`: JSONB nullable
- `evaluation`: JSONB nullable
- `started_at`, `completed_at`

### `incidents`
- `id`: UUID
- `project_id`: FK
- `title`: string
- `symptom`: text
- `cause`: text nullable
- `resolution`: text nullable
- `services`: JSONB
- `tags`: JSONB
- `occurred_at`: timestamp
- `source`: (`manual`, `generated`, `imported`)
- `outcome`: JSONB

### `audit_logs`
- `id`: UUID
- `project_id`: FK nullable
- `execution_id`: FK nullable
- `actor`: string
- `action`: string
- `resource_type`: string
- `resource_id`: string nullable
- `details`: JSONB
- `created_at`

## 5.2 Data integrity requirements

- Use foreign keys and indexes for project IDs, execution IDs, timestamps, and status fields.
- Keep an append-only audit log. Do not update or delete historical audit entries through normal APIs.
- Do not store secrets in `input_payload`, `result_payload`, logs, prompts, or OpsMemory.
- Store model version and feature schema version with every prediction.
- Store the exact plan hash associated with every approval and apply.
- Store timestamps in UTC and render local time only in UI.

---

# 6. API Contract

Use `/api/v1`. Validate requests and responses with Pydantic. Return consistent error structures.

## 6.1 Health and metadata

- `GET /health` — process health.
- `GET /ready` — readiness including database connectivity.
- `GET /api/v1/version` — application version and enabled adapter modes.

## 6.2 Projects and requirements

- `POST /api/v1/projects`
- `GET /api/v1/projects`
- `GET /api/v1/projects/{project_id}`
- `POST /api/v1/projects/{project_id}/requirements`
- `GET /api/v1/projects/{project_id}/requirements/latest`

Requirement submission must reject invalid or contradictory values, for example negative traffic, budget, storage, or latency targets.

## 6.3 Provisioning workflow

- `POST /api/v1/projects/{project_id}/provision`
  - Input: requirements ID or requirements payload.
  - Output: execution ID and initial status.
- `GET /api/v1/executions/{execution_id}`
- `GET /api/v1/executions/{execution_id}/events`
- `GET /api/v1/executions/{execution_id}/artifacts`

The workflow should be asynchronous. Do not hold the HTTP request open while Terraform runs.

## 6.4 Approvals

- `GET /api/v1/approvals?status=pending`
- `GET /api/v1/approvals/{approval_id}`
- `POST /api/v1/approvals/{approval_id}/approve`
- `POST /api/v1/approvals/{approval_id}/reject`

Approval request must include a reviewer identity and optional comment. The approval must be bound to the exact Terraform plan hash. If the plan changes, the old approval becomes invalid and a new approval is required.

## 6.5 Monitoring and anomaly events

- `GET /api/v1/projects/{project_id}/metrics/summary`
- `GET /api/v1/projects/{project_id}/anomalies`
- `POST /api/v1/anomalies/{anomaly_id}/acknowledge`
- `POST /api/v1/anomalies/{anomaly_id}/resolve`

## 6.6 Recommendations and experiments

- `GET /api/v1/projects/{project_id}/recommendations`
- `POST /api/v1/recommendations/{recommendation_id}/experiment`
- `GET /api/v1/experiments/{experiment_id}`
- `GET /api/v1/experiments/{experiment_id}/report`
- `POST /api/v1/recommendations/{recommendation_id}/request-deployment`

## 6.7 Cost

- `GET /api/v1/projects/{project_id}/cost/estimate`
- `GET /api/v1/projects/{project_id}/cost/actual`
- `GET /api/v1/projects/{project_id}/cost/variance`

Every cost response must identify its source, currency, time range, timestamp, and whether it is estimated, forecast, or actual.

---

# 7. Phase 1 — Foundation and Harness

**Target:** Days 1–2  
**Priority:** P0 — must be completed before advanced AI work.

## 7.1 Deliverables

- Repository and branch protection.
- Docker Compose local environment.
- FastAPI skeleton.
- PostgreSQL schema and migrations.
- Demo app.
- Prometheus and Grafana.
- Mock adapters and deterministic test fixtures.
- API contracts and shared Pydantic schemas.
- CI pipeline with lint, format, unit tests, and build.

## 7.2 Demo application

Build a small Python web app exposing:

- `GET /health`: returns healthy status.
- `GET /work`: performs configurable CPU or I/O work; must be safe and bounded.
- `GET /metrics`: Prometheus metrics.

Expose metrics such as:
- HTTP request count by route and status.
- Request duration histogram.
- In-flight requests.
- Error count.
- Optional synthetic work duration.
- Process CPU/memory if available.

Do not expose sensitive request data as metric labels. Avoid high-cardinality labels such as user IDs.

## 7.3 Harness-first rule

Before training any ML model, implement:
- Locust traffic scenarios.
- Metrics collection and export.
- Scenario metadata.
- Ground-truth event labels.
- Repeatable workload configuration.
- A script that runs a scenario and saves metrics with timestamps.

Every generated dataset row must be traceable to:
- scenario ID,
- run ID,
- infrastructure profile/version,
- workload phase,
- timestamp,
- expected label (normal/anomaly type).

## 7.4 Dataset plan

Generate a controlled dataset using the demo application and Locust.

Initial scenarios:
1. Normal steady traffic.
2. Short traffic spike.
3. Sustained high traffic.
4. Low traffic / underutilization.
5. Increased application work per request.
6. Injected application error-rate increase.
7. Optional CPU saturation.

Record features in fixed windows, initially 60 seconds:
- request rate,
- P50/P95/P99 latency,
- error rate,
- CPU utilization,
- memory utilization,
- in-flight requests,
- throughput,
- optional network I/O.

Keep training, validation, and test data separated by **run**, not random row split, to reduce leakage from adjacent time windows. Save the feature schema and dataset version.

Ground-truth labels are derived from scenario schedules and injected events, not from the model itself.

## 7.5 Phase 1 acceptance criteria

- `docker compose up --build` starts all required local services.
- `/health` and `/metrics` work.
- Prometheus scrapes the demo app.
- Grafana can display request rate and latency.
- Locust can run at least normal and spike scenarios.
- Metrics can be exported with scenario/run IDs.
- Database migrations run from a clean database.
- CI runs lint and tests successfully.
- A team member can follow README to start the project without undocumented steps.

---

# 8. Phase 2 — Infrastructure Engineering

**Target:** Days 3–5

## 8.1 Requirements intake

Create a validated requirements schema with:
- application type,
- expected users,
- expected requests per second,
- traffic profile,
- latency target,
- availability target,
- monthly budget,
- data storage size,
- database requirement,
- region,
- security/compliance constraints.

The UI/API should explain missing or contradictory values. Allow an explicit `unknown` where the user genuinely does not know a value. The planner must state assumptions rather than silently filling critical unknowns.

## 8.2 Architecture Planner Agent

Input: validated requirements.

Output must be structured JSON matching a Pydantic schema, not free-form prose.

Example output:

```json
{
  "profile_id": "small_web_app",
  "region": "eu-north-1",
  "components": [
    {"type": "ec2", "purpose": "application", "size_class": "small"}
  ],
  "network_exposure": ["https"],
  "availability_notes": ["single-instance design has a single point of failure"],
  "assumptions": ["traffic is expected to be moderate"],
  "risks": ["single instance does not provide high availability"],
  "rationale": "The selected profile is the lowest-complexity option that appears to satisfy the stated workload."
}
```

Requirements:
- `profile_id` must be from the allowlist.
- Validate all fields.
- Reject unsupported resource types.
- Include assumptions, risks, and requirement-to-design mapping.
- Do not claim high availability if the selected design has a single point of failure.
- Do not choose a profile that violates hard constraints without clearly returning `not_feasible`.

## 8.3 Architecture selection

Use a hybrid approach:
1. Deterministic pre-filter based on hard constraints.
2. LLM ranks/explains remaining approved profiles.
3. Pydantic validates the result.
4. Deterministic validator checks profile compatibility.
5. User selects/approves the proposed architecture.

Do not rely on an LLM to calculate exact AWS pricing.

## 8.4 Terraform generation

Implement reviewed Terraform modules and profile templates.

The generator should:
- accept only validated profile ID and typed module variables;
- render Terraform variables or JSON tfvars;
- use safe variable encoding, not string concatenation into HCL;
- create an immutable per-execution working directory;
- write a manifest linking generated files to project/execution/profile;
- never overwrite an earlier execution;
- never accept arbitrary shell snippets or Terraform source from an LLM.

Terraform module requirements:
- variables have types, descriptions, defaults where safe, and validation blocks;
- outputs expose non-secret resource identifiers;
- resource names are tagged with project/execution IDs where possible;
- no hard-coded credentials;
- least-privilege security group rules;
- no public database access;
- encryption enabled where supported;
- use secure defaults.

## 8.5 Terraform validation pipeline

Run in order:
1. `terraform fmt -check -recursive`
2. `terraform init` using approved provider/module sources.
3. `terraform validate`
4. Checkov scan.
5. OPA/Conftest policy checks.
6. `terraform plan -out=<plan_file>`
7. `terraform show -json <plan_file>` for structured review.
8. Infracost breakdown using the plan or supported Terraform directory workflow.

The backend must:
- use fixed executable paths/configured binaries;
- pass arguments as an array, never shell-interpolated strings;
- set execution timeout and output-size limits;
- capture stdout/stderr safely;
- redact secrets;
- store artifact paths and hashes;
- return structured errors.

## 8.6 Security policies

Initial policies should fail the pipeline for:
- unrestricted SSH/RDP ingress from the public internet;
- public database exposure;
- unencrypted storage where encryption is supported;
- overly broad IAM permissions where detectable;
- missing required tags;
- public S3 access unless explicitly allowed;
- missing required resource limits where applicable.

Warnings may include:
- single-instance availability risk;
- missing autoscaling;
- expensive network components;
- unpinned module/provider versions.

Security failures cannot be waived by the LLM. Any manual exception must be explicit, audited, and approved by an authorized reviewer.

## 8.7 Cost estimation

Use Infracost as the primary Terraform cost estimator.

Optionally use AWS Pricing API for comparison or catalogue guidance. Do not duplicate the entire pricing engine unless necessary.

Cost result must include:
- currency,
- estimated monthly total,
- resource-level breakdown,
- assumptions,
- region,
- usage assumptions,
- timestamp,
- source (`infracost`, `aws_pricing_api`, or mock).

Compare architecture candidates on cost only after normalizing assumptions. Clearly indicate missing/unsupported resource pricing.

Cost estimation is not actual billing. Store:
- `estimated_cost`,
- `forecast_cost`,
- `actual_cost`
as separate concepts.

## 8.8 Deployment approval and execution

Workflow states:

```text
CREATED
 -> REQUIREMENTS_VALIDATED
 -> ARCHITECTURE_PROPOSED
 -> TERRAFORM_GENERATED
 -> VALIDATING
 -> COSTED
 -> PLAN_READY
 -> WAITING_APPROVAL
 -> APPROVED
 -> APPLYING
 -> DEPLOYED
```

Failure/rejection states:
- `VALIDATION_FAILED`
- `SECURITY_BLOCKED`
- `COST_REVIEW_REQUIRED`
- `REJECTED`
- `APPLY_FAILED`
- `CANCELLED`

Deployment rules:
- No apply before explicit approval.
- Approval is tied to exact plan hash.
- Recompute/verify plan hash immediately before apply.
- If plan changed, invalidate approval.
- Record actor, timestamp, plan hash, Terraform version, provider lock file, and execution output.
- Never use `-auto-approve` without a valid approval record; the runner may use it only after verifying that record.
- Use a sandbox account and least-privilege role.
- Remote state must be configured with locking and encryption. Use the currently recommended S3 locking mechanism supported by the selected Terraform version; document the exact configuration.
- Do not store state files in Git.

## 8.9 Phase 2 acceptance criteria

Given a valid requirement:
- architecture proposal is generated from the approved catalogue;
- Terraform files are generated in a unique execution directory;
- Terraform fmt/validate passes;
- security scan and policy results are recorded;
- Infracost returns a cost breakdown or a clearly labelled unsupported/mock result;
- a plan is created and hashed;
- deployment is blocked before approval;
- after approval, the exact plan is applied to the sandbox;
- deployed resource inventory and outputs are recorded.

---

# 9. Phase 3 — Infrastructure Intelligence

**Target:** Days 6–8

## 9.1 Monitoring

Prometheus collects:
- demo application metrics;
- EC2/node metrics through an appropriate exporter;
- optional infrastructure-level metrics available from AWS exporters/APIs.

Grafana dashboards:
1. Application overview: request rate, error rate, latency.
2. Infrastructure: CPU, memory, network, disk where available.
3. Cost: estimated versus actual where data exists.
4. Anomalies: score, detector, severity, timestamp.
5. Experiment comparison: baseline and candidate.

Provide dashboard provisioning files in the repository so dashboards can be recreated.

## 9.2 AWS actual cost tracking

Use Cost Explorer or Cost and Usage Report data. Billing data can be delayed; do not present it as real-time.

Capture:
- service-level cost,
- date range,
- currency,
- account/region dimensions where available,
- retrieval timestamp,
- source and granularity.

Create budget threshold checks, but avoid making claims that the AWS Budget notification is instantaneous. For local mode, use a mock billing adapter with seeded data.

## 9.3 Telemetry feature pipeline

Build a reproducible pipeline:
1. Query Prometheus for a defined time range.
2. Resample to fixed time windows.
3. Aggregate counters/rates correctly.
4. Handle missing data explicitly.
5. Create features.
6. attach scenario/run labels where known.
7. validate schema and ranges.
8. persist dataset version and metadata.

Suggested initial features:
- `request_rate_rps`
- `throughput_rps`
- `latency_p50_ms`
- `latency_p95_ms`
- `latency_p99_ms`
- `error_rate`
- `cpu_utilization_pct`
- `memory_utilization_pct`
- `in_flight_requests`
- `work_duration_ms`

Avoid using future information in a feature. Any rolling window must be causal (past and current observations only).

## 9.4 Anomaly detection

Initial model: Isolation Forest.

Baselines:
- fixed thresholds;
- rolling mean/standard deviation or robust median/MAD;
- optional simple EWMA detector.

Training:
- fit only on training data;
- tune contamination/threshold on validation data;
- evaluate once on held-out test runs;
- save model, feature order, scaler if used, threshold, model version, and training metadata;
- track experiment in MLflow.

Prediction API:
- `POST /predict`
- input contains feature schema version and feature values;
- output includes anomaly flag, score, severity, model name/version, and timestamp.

Example response:

```json
{
  "is_anomaly": true,
  "score": 0.81,
  "severity": "warning",
  "detector": "isolation_forest",
  "model_version": "iforest-v1",
  "feature_schema_version": "telemetry-v1",
  "timestamp": "2026-01-01T12:00:00Z"
}
```

Do not assume Isolation Forest score is a calibrated probability. Call it an anomaly score.

## 9.5 Evaluation metrics

For labelled anomalies:
- precision,
- recall,
- F1,
- PR-AUC,
- false positives per hour/day,
- detection delay,
- results per scenario type.

Because anomaly data may be imbalanced, report PR-AUC and precision/recall, not accuracy alone.

If the ML model does not beat the threshold/statistical baseline, keep the simpler detector as production default and report the result honestly. The project still has value through its end-to-end infrastructure engineering and controlled optimization workflow.

## 9.6 OpsMemory

Purpose: retrieve relevant previous incidents, remediation records, and experiment outcomes to ground decisions.

Minimum record types:
- incident;
- runbook/remediation;
- optimization experiment;
- deployment outcome.

Each record should have:
- title;
- symptom/condition;
- affected resources/services;
- metric context;
- action taken;
- result;
- success/failure;
- tags;
- timestamp;
- source;
- embedding (optional).

MVP implementation:
- PostgreSQL structured storage.
- Keyword/tag filtering first.
- Add pgvector semantic retrieval only if feasible.
- Return source IDs and evidence fields.
- Never let retrieved text override system policy or tool safety rules.

Retrieval output should include:
- matching record ID;
- similarity/rank;
- summary;
- previous action;
- observed outcome;
- caveats.

Evaluation:
- build a small labelled query set;
- measure Precision@K and Recall@K;
- inspect relevance manually;
- compare keyword retrieval with semantic retrieval if implemented.

## 9.7 Decision engine

Input:
- current telemetry summary;
- anomaly event;
- estimated/actual cost context;
- SLO targets;
- security/policy state;
- relevant OpsMemory results;
- available optimization actions.

Output:
- `resize`, `scale_up`, or `no_action`;
- evidence;
- expected cost effect (estimate only);
- expected performance effect;
- risk level;
- assumptions;
- reason for no action where applicable.

Decision rules:
- If security state is blocked, do not recommend deployment.
- If telemetry is insufficient, return `no_action` or request more observation.
- If latency/throughput violates SLO and capacity is constrained, consider `scale_up`.
- If utilization is consistently low over a sufficiently long observation window and SLOs have headroom, consider `resize`.
- Do not resize based on a single low sample.
- Prefer no action when evidence is weak or signals conflict.

LLM may explain or rank safe candidates, but deterministic constraints must validate the output.

## 9.8 Phase 3 acceptance criteria

- Prometheus data is queryable and dashboarded.
- Feature pipeline creates versioned datasets.
- Isolation Forest and at least one baseline are evaluated.
- Predictions are served through a documented API.
- Anomaly events are stored with model and feature versions.
- OpsMemory can retrieve seeded incident/experiment records.
- Decision engine returns a validated action with evidence and risk.

---

# 10. Phase 4 — Infrastructure Evolution and Experimental Validation

**Target:** Days 9–11  
**This is the key differentiating phase.**

## 10.1 Optimization action catalogue

Implement two actions first:

### Action A: `resize`
- Select a smaller/larger approved EC2 instance type from a configured allowlist.
- Candidate must preserve architecture compatibility.
- Check CPU/memory history over a configured observation window.
- Check P95 latency, throughput, and error-rate headroom.
- Do not resize if the workload is highly bursty without enough history.
- Generate Terraform variable change, not arbitrary Terraform code.

### Action B: `scale_up`
- Increase instance count or move to a supported larger capacity profile.
- For MVP, this can mean selecting a larger instance profile or increasing a small fixed count in the supported module.
- Do not implement sophisticated autoscaling unless the base scenario is stable.

### Action C: `no_action`
Return no action if:
- evidence is insufficient;
- anomaly is likely transient;
- candidate violates budget or security;
- expected gain is negligible;
- SLO risk is too high.

## 10.2 Candidate generation

For each recommendation:
1. Load current infrastructure version and Terraform variables.
2. Create a new candidate version in a separate directory.
3. Apply only allowlisted variable changes.
4. Run fmt, validate, security policy, and cost estimation.
5. Create a Terraform plan.
6. Store plan hash and candidate metadata.
7. Do not apply to the production environment.

## 10.3 Isolated experiment environment

Use a separate AWS sandbox environment or an isolated deployment namespace/account where feasible.

Requirements:
- baseline and candidate configurations must be identifiable;
- workload profile must be repeatable;
- use equivalent test duration and request pattern;
- capture environment differences;
- enforce maximum duration and budget;
- clean up resources after experiment, including on failure;
- do not run experiment against production.

For cost-sensitive teams, first support local/simulated experiments, then AWS experiments if budget permits. Label the result accordingly.

## 10.4 Baseline and candidate workload replay

Run the same Locust scenario against:
- baseline configuration;
- candidate configuration.

Control:
- same Locust users/ramp-up/duration;
- same test application version;
- same request mix;
- comparable environment;
- warm-up period;
- measurement period;
- repeat runs where time permits.

Capture:
- average and P95/P99 latency;
- throughput;
- error rate;
- CPU and memory;
- estimated hourly/monthly infrastructure cost;
- experiment duration;
- resource configuration.

Do not compare results from substantially different load profiles as if they were equivalent.

## 10.5 Candidate evaluation

Use hard constraints first, then rank feasible candidates.

Hard constraints:
- security scan must pass;
- Terraform validation must pass;
- error rate must not exceed configured maximum;
- P95 latency must satisfy the target or remain within an agreed regression tolerance;
- throughput must meet the minimum;
- candidate cost must be within budget;
- experiment must complete and clean up successfully.

For feasible candidates, report:
- estimated cost delta;
- observed performance delta;
- SLO status;
- reliability/error-rate change;
- security result;
- confidence/limitations;
- recommendation.

Example evaluation payload:

```json
{
  "passed": true,
  "baseline": {
    "p95_latency_ms": 210,
    "throughput_rps": 45,
    "error_rate": 0.002,
    "estimated_monthly_cost": 85
  },
  "candidate": {
    "p95_latency_ms": 190,
    "throughput_rps": 47,
    "error_rate": 0.001,
    "estimated_monthly_cost": 72
  },
  "deltas": {
    "cost_percent": -15.3,
    "p95_latency_percent": -9.5,
    "throughput_percent": 4.4
  },
  "constraints": {
    "security_passed": true,
    "latency_passed": true,
    "error_rate_passed": true,
    "budget_passed": true
  },
  "limitations": ["Results are from a controlled test workload."]
}
```

Use correct sign conventions and document them. Negative cost delta means lower cost; negative latency delta means lower latency.

## 10.6 Experiment cleanup

Cleanup is mandatory:
- run in a `finally`/deferred cleanup path;
- record cleanup status;
- retry safe cleanup operations;
- alert if cleanup fails;
- never report experiment as fully complete while resources remain;
- provide a manual cleanup command and resource inventory.

## 10.7 Phase 4 acceptance criteria

- At least one candidate is generated from a recommendation.
- Candidate passes Terraform and security validation.
- Baseline and candidate receive equivalent workload tests.
- Metrics and cost estimates are captured.
- Candidate is passed/rejected based on explicit constraints.
- Experiment report is persisted and retrievable.
- Experiment resources are cleaned up or explicitly reported as requiring cleanup.
- No experiment directly modifies production infrastructure.

---

# 11. Phase 5 — Safe Deployment, Recovery, and Continuous Learning

**Target:** Days 12–13

## 11.1 Approval

Present:
- current infrastructure version;
- proposed candidate version;
- Terraform plan summary;
- plan hash;
- estimated cost difference;
- measured experiment results;
- security scan result;
- SLO impact;
- risk and limitations.

Require explicit approval. Rejection must be recorded and must not trigger apply.

## 11.2 Exact-plan deployment

Before apply:
- verify approval status;
- verify plan hash matches approved hash;
- verify infrastructure state has not changed;
- verify plan artifact exists and is associated with the candidate;
- verify no policy/security block;
- verify AWS account and region are expected.

Apply only the approved plan. If any check fails, stop and require a new plan and approval.

## 11.3 Post-deployment guardrails

For a configurable observation period:
- monitor latency;
- monitor error rate;
- monitor throughput;
- monitor CPU/memory;
- monitor available cost indicators.

Define rollback/restore triggers before deployment. Example:
- error rate exceeds threshold for N consecutive windows;
- P95 latency exceeds target by configured tolerance for N windows;
- health checks fail;
- deployment fails to stabilize.

Use conservative thresholds and avoid reacting to one noisy data point.

## 11.4 Recovery strategy

Terraform does not provide a universal transactional rollback. Implement recovery as:
1. retain previous known-good Terraform configuration and state history;
2. generate a restoration plan using the previous configuration;
3. validate and review the restoration plan;
4. require approval unless a separately authorized emergency policy exists;
5. apply restoration plan;
6. verify health and record outcome.

For stateful resources or data migrations, do not claim rollback unless a separate backup/restore procedure exists. MVP should avoid modifying database schema/data during optimization.

## 11.5 Continuous learning

After deployment:
- compare predicted and observed cost/performance deltas;
- store actual experiment and deployment outcomes in OpsMemory;
- record whether recommendation succeeded, partially succeeded, or failed;
- update retrieval records;
- do not automatically retrain models on every event;
- version training datasets and models;
- retrain only through an explicit reproducible pipeline.

## 11.6 Phase 5 acceptance criteria

- Rejected approval never applies infrastructure.
- Modified plan invalidates previous approval.
- Approved plan is applied exactly.
- Post-deployment monitoring checks configured guardrails.
- Recovery procedure is demonstrated in a controlled test.
- Deployment outcome is written to audit log and OpsMemory.

---

# 12. Phase 6 — Testing, Evaluation, and Demonstration

**Target:** Day 14 onward

## 12.1 Test pyramid

### Unit tests
- Pydantic validation.
- Architecture catalogue selection.
- Terraform variable generation.
- Cost response normalization.
- Feature aggregation.
- Decision rules.
- Experiment evaluation logic.
- Plan hash and approval checks.

### Integration tests
- API + database.
- Workflow + mock LLM.
- Workflow + mock Terraform runner.
- Prometheus query adapter.
- ML prediction service.
- OpsMemory retrieval.
- Experiment runner with fake cloud adapter.

### End-to-end tests
- Requirements → architecture → Terraform → validation → cost → plan → approval → mock apply.
- Telemetry → anomaly → memory retrieval → recommendation.
- Recommendation → candidate → experiment → evaluation → approval → mock deployment.
- Failed apply → recovery workflow.

### Infrastructure tests
- `terraform fmt`.
- `terraform validate`.
- Checkov.
- OPA/Conftest.
- Plan JSON policy tests.
- Sandbox smoke test.

## 12.2 Evaluation design

### Anomaly detection
Baselines:
- fixed threshold;
- rolling statistical detector;
- Isolation Forest.

Metrics:
- precision;
- recall;
- F1;
- PR-AUC;
- false positives per hour;
- detection delay;
- performance by scenario.

Ablations:
- CPU-only features;
- application-only features;
- combined features;
- without rolling-window features.

Fallback:
- use deterministic thresholds/statistical detector if ML does not outperform baseline;
- retain ML as an experimental comparison;
- document why.

### Architecture and cost estimation
Measure:
- requirement satisfaction;
- valid Terraform generation rate;
- security policy pass rate;
- plan success rate;
- estimate coverage;
- estimate-to-billing variance where attribution and time windows allow.

Do not claim precise actual-vs-estimated accuracy if AWS billing granularity or shared resources make attribution unreliable.

### OpsMemory
Compare:
- keyword/tag retrieval;
- semantic retrieval (if available).

Measure:
- Precision@K;
- Recall@K;
- retrieval latency;
- human relevance rating.

### Optimization
Compare:
- no-change baseline;
- simple rule-based recommendation;
- EvoOps evidence-driven recommendation/experiment workflow.

Measure:
- estimated cost delta;
- observed performance delta;
- SLO compliance;
- error rate;
- candidate rejection rate;
- experiment reproducibility;
- cleanup success.

Ablations:
- without OpsMemory;
- without ML anomaly input (rules only);
- without experiment validation;
- without cost objective.

The most important comparison is whether the experiment gate prevents unsafe or ineffective recommendations from reaching deployment, not whether an LLM sounds more convincing.

## 12.3 Demo scenario

Use one coherent story:

1. User enters requirements for a small web application.
2. EvoOps proposes a supported architecture and explains assumptions.
3. User selects the architecture.
4. EvoOps generates Terraform, estimates cost, and runs security checks.
5. User approves deployment.
6. AWS sandbox resources are created.
7. Locust sends normal traffic, then a controlled spike or low-utilization workload.
8. Monitoring and anomaly detection identify the condition.
9. OpsMemory retrieves a related prior incident/experiment.
10. Decision engine proposes `resize`, `scale_up`, or `no_action`.
11. EvoOps creates a candidate Terraform change.
12. Candidate is validated and tested in isolation.
13. EvoOps compares cost/performance and rejects or accepts the candidate.
14. User approves the candidate.
15. EvoOps applies the exact approved plan.
16. Post-deployment guardrails verify the result.
17. Outcome is stored in OpsMemory.
18. Temporary AWS resources are destroyed after the demo.

Prepare a backup video and seeded local-mode demonstration in case AWS, billing APIs, or external LLM services are unavailable.

---

# 13. Security, Reliability, and Operational Requirements

## 13.1 Secrets and identity
- Use IAM roles/temporary credentials where possible.
- Use least privilege.
- Never put AWS access keys in source code.
- Redact credentials and sensitive values from logs.
- Separate local mock mode from live AWS mode.
- Require explicit configuration to enable live deployment.

## 13.2 Command execution
- Never execute arbitrary LLM-generated commands.
- Use fixed executable allowlists.
- Use argument arrays, not shell strings.
- Enforce timeouts, working-directory restrictions, and output limits.
- Restrict generated Terraform directories to a known workspace root.
- Prevent path traversal.

## 13.3 API security
- Validate all input.
- Add authentication/authorization before any shared or externally accessible deployment.
- Enforce project-level access checks.
- Protect approval endpoints.
- Add rate limits where appropriate.
- Avoid exposing internal command output or secrets in API errors.

## 13.4 Reliability
- Use explicit workflow states.
- Make long-running operations asynchronous.
- Ensure retries are idempotent where possible.
- Use execution IDs and idempotency keys for requests that create resources.
- Persist step status before/after external actions.
- Handle timeouts and partial failures.
- Always run experiment cleanup.

## 13.5 Auditability
Audit:
- requirement submissions and changes;
- architecture selection;
- generated Terraform version;
- security and cost reports;
- plan hash;
- approval/rejection;
- apply/destroy;
- anomaly event;
- recommendation;
- experiment start/end;
- cleanup;
- recovery action.

---

# 14. Team Ownership

Suggested ownership for five people. Ownership does not remove the need for shared integration and review.

| Member | Main responsibility | Secondary responsibility |
|---|---|---|
| 1 — Cloud/Terraform | AWS, Terraform modules, state, deployment runner | Architecture profile catalogue |
| 2 — IaC governance/cost | Checkov, OPA, Infracost, pricing, plan review | Approval/audit checks |
| 3 — Observability/experiments | Demo app, Locust, Prometheus, Grafana, experiment runner | Telemetry dataset generation |
| 4 — ML | Feature pipeline, Isolation Forest, baselines, MLflow, serving | Evaluation reports |
| 5 — AI/backend | FastAPI, LangGraph, planner/generator/decision, OpsMemory | Workflow integration |

Every phase should have:
- one owner;
- one reviewer;
- tests;
- documented acceptance result;
- integration check before merging.

---

# 15. Phased Delivery and What to Cut

## Phase 1 — Foundation and harness
**Must keep:** Compose, database, demo app, Prometheus, Locust, dataset collection, CI.  
**Cut if late:** Grafana polish, advanced UI, MLflow deployment.

## Phase 2 — Infrastructure engineering
**Must keep:** one AWS profile, Terraform validate/plan, security checks, cost estimate, approval gate, one successful sandbox deployment.  
**Cut if late:** extra architecture profiles, RDS profile, AWS Pricing API comparison, advanced network design.

## Phase 3 — Infrastructure intelligence
**Must keep:** telemetry pipeline, baseline detector, one ML detector, anomaly API, minimal OpsMemory.  
**Cut if late:** semantic/vector retrieval, live billing integration, advanced model tuning.

## Phase 4 — Evolution experiments
**Must keep:** one optimization action, isolated candidate test, comparable workload replay, SLO/cost evaluation, cleanup.  
**Cut if late:** second optimization action, repeated statistical trials, sophisticated Pareto ranking.

## Phase 5 — Safe deployment
**Must keep:** approval bound to plan hash, exact-plan apply, audit, recovery demonstration.  
**Cut if late:** automatic rollback trigger; keep a manual, tested restoration workflow.

## Phase 6 — Evaluation and demo
**Must keep:** reproducible end-to-end demo, baseline comparisons, honest limitations, cleanup.  
**Cut if late:** extra dashboards, UI polish, additional model ablations.

**Never cut:** approval gate, security validation, plan-hash verification, experiment isolation, cleanup, or audit trail.

---

# 16. Definition of Done — Whole Project

The MVP is complete only when all of the following are true:

- [ ] Local environment starts using documented commands.
- [ ] Requirements are validated and persisted.
- [ ] Architecture planner returns a schema-valid supported profile.
- [ ] Terraform is generated from approved modules/templates.
- [ ] Terraform fmt/validate succeeds for the demo profile.
- [ ] Security scans and policy checks run and their results are stored.
- [ ] Infracost returns an estimate or an explicit unsupported/mock status.
- [ ] A Terraform plan is generated and hashed.
- [ ] Apply is impossible without approval.
- [ ] The approved plan is applied to an AWS sandbox or a clearly labelled mock environment.
- [ ] Prometheus collects app/infra metrics and Grafana displays them.
- [ ] Locust produces repeatable traffic scenarios.
- [ ] Dataset generation preserves run/scenario labels.
- [ ] Anomaly detector is evaluated against simple baselines.
- [ ] Anomaly events are persisted.
- [ ] OpsMemory retrieves relevant incident/experiment records.
- [ ] Decision engine produces a validated recommendation or `no_action`.
- [ ] At least one candidate optimization is generated.
- [ ] Candidate is tested separately from production.
- [ ] Baseline/candidate workload replay is comparable.
- [ ] Candidate evaluation includes cost and SLO constraints.
- [ ] Experiment cleanup is verified.
- [ ] Human approval is required for production adoption.
- [ ] Exact approved plan hash is checked before apply.
- [ ] Recovery/restoration is tested.
- [ ] Audit trail links requirements, infrastructure versions, plans, approvals, experiments, and outcomes.
- [ ] README and demo instructions are complete.

---

# 17. Decisions to Confirm Before Live AWS Deployment

The coding agent may implement local/mock mode immediately. Before enabling live deployment, the team must confirm:

1. AWS account and region.
2. Sandbox account or isolated environment.
3. Maximum project budget and automatic cleanup policy.
4. IAM role and allowed resource types.
5. Terraform version and provider versions.
6. Whether RDS is required for the demo.
7. Whether actual billing integration is available.
8. Which LLM provider/model is available and its budget.
9. Authentication approach for the demo.
10. Whether experiments can create temporary AWS resources or must remain simulated/local.

Until these are confirmed, default to `AWS_USE_MOCK=true` and `TERRAFORM_AUTO_APPROVE=false`.

---

# 18. Final Engineering Guidance

Build EvoOps as a **safe infrastructure engineering and evolution system**, not as a collection of disconnected AI agents.

The strongest demonstration is not “the AI detected an anomaly.” It is:

> EvoOps understands a workload requirement, creates a validated infrastructure plan, deploys it with approval, observes real behavior, proposes a bounded infrastructure change, tests that change under a comparable workload, proves whether the change improves the cost/performance trade-off without violating constraints, and only then asks permission to deploy it.

Prioritize correctness, reproducibility, safety, and measurable evidence over the number of agents or tools.
