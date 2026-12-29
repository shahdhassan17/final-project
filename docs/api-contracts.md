# API contracts

> F02 starting point. Agree on these before the backend and the agents are written.
> Changing a shape later costs a day.

## Backend

### POST /requirements

```json
{
  "app_name": "evoops-demo",
  "region": "eu-north-1",
  "expected_users": 100,
  "budget": 50
}
```

Returns the created plan id and the variables the agent chose.

### POST /plans/{plan_id}/approve

Stores the approver, the timestamp and the plan hash. Refuses when the security gate
failed or the hash does not match the saved plan file.

### POST /plans/{plan_id}/reject

Stores who rejected it and why.

## Demo app

- `GET /health` returns `{"status": "ok"}`
- `GET /work?seconds=5` burns CPU for the given duration and returns when done
- `GET /metrics` returns Prometheus text format

## ML service

### POST /predict

```json
{ "cpu": 42.1, "memory": 63.0, "p95_ms": 180, "error_rate": 0.2, "rps": 25 }
```

Returns:

```json
{ "is_anomaly": false, "score": 0.12 }
```

TODO: decide the threshold and whether the score is raw or normalised.
