# Architecture

> F02 starting point. Fill in the parts marked TODO as a team, before writing feature code.

## Flow

```mermaid
flowchart LR
    A[POST /requirements] --> B[Terraform agent fills tfvars]
    B --> C[terraform plan -> tfplan.json]
    C --> D{Security gate: checkov}
    C --> E{Cost gate: infracost}
    D --> F[Approval POST /plans/id/approve]
    E --> F
    F --> G[apply the saved plan]
    G --> H[Experiment: baseline vs candidate]
    H --> I[Monitoring: Prometheus + Grafana]
    I --> J[Anomaly detection POST /predict]
    I --> K[Experiment report: pass or fail]
    K --> L[(OpsMemory)]
```

## Components

| Component | Runs where | Owner track |
|---|---|---|
| Backend API (FastAPI + Postgres) | Docker Compose | Backend |
| Terraform template | local + AWS | Infrastructure |
| Security gate (Checkov) | local | Cost and security |
| Cost gate (Infracost) | local | Cost and security |
| Demo app + monitoring | Docker Compose | Application and monitoring |
| Anomaly model + /predict | local | ML |

## Decisions

- TODO: where the plan file lives between approval and apply, and how its hash is stored.
- TODO: which port the demo app exposes on the EC2 host.
- TODO: how the backend calls the ML service (in-process import, HTTP, or a subprocess).

## Out of scope

OPA, remote Terraform state, autoscaling, multiple AWS templates, Slack, multi-cloud.
