---
name: evoops-observability-cost
description: Implement or review EvoOps Prometheus metrics, Grafana dashboards, telemetry ingestion, alerting, AWS cost ingestion, cost attribution, and estimated-versus-actual cost reporting.
---

# EvoOps Observability and Cost Engineering

## Observability principles
- Instrument user-visible service behavior as well as infrastructure saturation.
- Prefer metrics with clear names, units, labels, and documented aggregation semantics.
- Avoid high-cardinality labels such as request IDs, user IDs, raw URLs, or unbounded exception strings.
- Keep metric labels stable and bounded (service, environment, region, instance/profile where justified).
- Use histograms for latency distributions and report percentiles with the aggregation caveats understood.
- Keep Prometheus scrape configuration and dashboard definitions version-controlled.
- Include service health, request rate, error rate, latency, CPU, memory, and experiment identifiers where useful.
- Alert on actionable conditions; document thresholds, severity, owner, and runbook.

## Cost semantics
- Distinguish three different values in APIs, dashboards, and database records:
  1. Estimated cost: calculated from a proposed/current configuration.
  2. Forecast cost: a projection based on observed usage or billing trends.
  3. Actual cost: billing data reported by AWS, which can be delayed and adjusted.
- Never present an estimate as actual spend.
- Record currency, time window, region, service/resource attribution, source, retrieval time, and data freshness.
- Treat missing billing data as unavailable, not zero.
- Document assumptions behind cost estimates: utilization, storage, transfer, hours, pricing region, discounts, and excluded services.
- Avoid claiming exact per-resource actual cost when the source only provides service-level allocation.

## Reliability and security
- Protect metrics and dashboards; do not expose internal endpoints publicly by default.
- Do not put secrets, personal data, or raw request content in metric labels.
- Apply timeouts and bounded retries to AWS billing APIs.
- Make ingestion idempotent and handle delayed/updated billing records.
- Track scrape failures, ingestion freshness, missing series, and adapter errors.

## Required tests
- Test metric names, labels, units, and cardinality-sensitive paths.
- Test missing/stale metrics and exporter failure.
- Test billing pagination, duplicate ingestion, delayed data, and missing-cost semantics.
- Test that estimated, forecast, and actual values remain distinguishable end to end.

## Completion report
List metrics added, dashboard/alert changes, cost source and freshness, assumptions, security considerations, and tests.
