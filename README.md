# EvoOps

EvoOps turns application requirements into AWS infrastructure, checks the cost and the
security of the resulting plan, measures a smaller instance against the current one, and
applies the change only after a human approves that exact plan.

The point is not to generate Terraform. The point is to make the path from "here is what
the app needs" to "here is a smaller, cheaper instance running in production" safe,
measurable and reversible.

## How it works

1. **Requirements.** The user submits `app_name`, `region`, `expected_users` and `budget`.
2. **Terraform.** A LangGraph agent fills the variables of a fixed Terraform template. The
   model never writes Terraform from scratch; it only selects values from an allowed set.
3. **Gates.** The saved plan is priced with Infracost and scanned with Checkov. A blocking
   security finding stops the plan here.
4. **Approval.** The approver, the timestamp and the plan hash are recorded. Only the plan
   whose hash matches the approval can be applied.
5. **Experiment.** The baseline and the candidate run the same workload. CPU, memory, P95
   latency, throughput, error rate and cost are compared, and the result is a pass or fail
   with reasons.
6. **Afterwards.** Monitoring keeps watching after every apply, and OpsMemory stores what
   was decided and what happened, so the next decision starts from evidence.

## Repository layout

| Path | Contents | Plan tasks |
|---|---|---|
| `backend/` | FastAPI service, Postgres, approval gate, cost and security functions | F03, I01, I05, I06, I07, E07 |
| `agents/` | LangGraph Terraform agent | I03 |
| `ml/` | Feature engineering, anomaly models, evaluation | M01, M02, M03, M04, T02 |
| `infra/terraform/` | The Terraform template: VPC, subnet, IGW, security group, EC2 | I02, I04, E01, E05, E06 |
| `monitoring/` | Prometheus, Grafana, node exporter, dashboards | F06, E08 |
| `experiments/` | Locust scenarios, telemetry datasets, experiment reports | I08, I09, E02, E03, E04 |
| `demo-app/` | FastAPI demo app with `/health`, `/work` and `/metrics` | F05 |
| `tests/` | Infrastructure and end-to-end tests | T03, T01 |
| `docs/` | Architecture, API contracts, dataset schema, runbook | F02, F07, T04 |

## Quick start

Requirements: Python 3.10+, Docker, and `terraform` for the infrastructure track.

```bash
make install          # creates .venv, installs dependencies, installs the git hooks
cp .env.example .env  # then fill it in
make run              # API on http://127.0.0.1:8000
make test
make lint
```

`docker compose up` starts the API and Postgres together.

## Milestones

| # | Milestone | Reached when |
|---|---|---|
| 1 | Local stack | Application, backend and monitoring run on one machine |
| 2 | Gates | Requirements produce a Terraform plan with cost and security reports |
| 3 | Intelligence | Anomaly detection and a rightsizing recommendation work |
| 4 | Loop | One full experiment, approval, apply and rollback cycle is done |
| 5 | Delivery | Tests are finished and the demo is ready |

## Conventions

Read `CONTRIBUTING.md` before your first pull request. The two rules that cost the most
when broken:

- **One person applies Terraform at a time.** Remote state is out of scope, so state is
  local and the person who runs `apply` owns it.
- **Every experiment ends with `terraform destroy`.** Nothing stays running overnight.

## Out of scope

OPA, remote Terraform state, autoscaling, multiple AWS templates, Slack, multi-cloud.
