# EvoOps

EvoOps is an AI-driven cloud infrastructure engineering platform: it takes
application requirements, proposes a supported AWS architecture, generates
Terraform from reviewed templates, estimates cost and runs security checks,
tests candidate optimizations in an isolated environment under a comparable
workload, and applies changes only after a human approves the exact plan.

**The authoritative design is
[`docs/EvoOps_Full_Implementation_Spec.md`](docs/EvoOps_Full_Implementation_Spec.md).**
Architecture decisions are recorded in [`docs/decisions/`](docs/decisions/).
Older planning documents were removed (see
[`docs/decisions/0001-spec-authoritative.md`](docs/decisions/0001-spec-authoritative.md)).

## Status

Phase 1 (foundation) is in progress, infrastructure-track scope first:
uv-managed environment, minimal backend stub, and the Checkov/Infracost
service helpers. Database schema, `/api/v1` endpoints, LangGraph
workflows, monitoring, and ML follow in their spec phases and are owned
by the respective tracks — see
[`docs/decisions/infra-handoff.md`](docs/decisions/infra-handoff.md) for
the current infra surface.

Defaults are always mock/local: no AWS credentials or LLM API key are
required to run the project, and nothing touches live AWS implicitly.

## Quick start (uv)

Requirements: [uv](https://docs.astral.sh/uv/getting-started/installation/),
Docker (for Compose), and — for the infrastructure track only —
`terraform`, `checkov`, and `infracost` (see `make infra-check`).

```bash
uv sync --all-packages   # creates .venv, installs Python 3.12 + all member deps (pinned by uv.lock)
cp .env.example .env     # fill in; never commit .env
uv run pytest            # test suite
uv run ruff check .      # lint
make run                 # API on http://127.0.0.1:8000 (GET /health)
docker compose up --build  # backend + demo-app + Postgres
```

Windows: `uv` works natively in PowerShell — use the `uv run …` commands
above directly; the Makefile shortcuts are for Unix shells.

## Repository layout

| Path | Contents | Track |
|---|---|---|
| `backend/` | FastAPI app; `app/services/` holds the Checkov/Infracost helpers | Backend (API/DB), Infra (services) |
| `demo-app/` | Demo workload app (`/health`, `/work`, `/metrics`) | Observability/experiments |
| `infra/terraform/` | Reviewed Terraform templates (spec Phase 2) | Infrastructure |
| `experiments/` | Locust scenarios and experiment reports | Experiments |
| `ml/` | Feature pipeline and anomaly models (spec Phase 3) | ML |
| `agents/` | LangGraph planner/generator/decision (spec Phase 2+) | AI/backend |
| `monitoring/` | Prometheus/Grafana configuration | Observability |
| `tests/` | Test suite | All |

## Conventions

See `CONTRIBUTING.md`. The rules that matter most:

- **LLMs propose, determinism disposes.** Terraform, security/policy
  tools, cost tools, and the approval record are authoritative; model
  output never bypasses them, and approval is bound to the exact plan hash.
- **Mock by default.** Never silently switch from mock to live AWS.
- **One person applies Terraform at a time**, and every experiment ends
  with cleanup. Never commit `.env`, state files, or plan files.

## Out of scope (per spec §1.2)

Multi-cloud, arbitrary LLM-generated Terraform, autonomous production
changes, Kubernetes provisioning, reinforcement learning, automatic
database rollback.
