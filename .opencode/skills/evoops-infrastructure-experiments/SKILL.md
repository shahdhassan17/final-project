---
name: evoops-infrastructure-experiments
description: Design or implement EvoOps isolated infrastructure experiments, candidate optimization evaluation, Locust workload replay, baseline comparisons, SLO gates, cleanup, and evidence-based recommendations.
---

# EvoOps Infrastructure Experiment Engineering

## Objective
Evaluate infrastructure candidates using comparable evidence before proposing production adoption. An experiment is not successful merely because the candidate deployed or reduced one metric.

## Experiment protocol
1. Define the hypothesis and candidate action (for example resize or scale up).
2. Record baseline architecture/version, region, instance profile, configuration, and estimated cost.
3. Define a repeatable workload profile: request mix, arrival rate, duration, warm-up, spike pattern, and dataset/seed where applicable.
4. Create an isolated candidate environment with explicit ownership tags, TTL, and cleanup plan.
5. Verify environment parity. Document unavoidable differences.
6. Replay the same workload profile against baseline and candidate under comparable conditions.
7. Collect latency percentiles, throughput, error rate, CPU/memory, saturation, availability, and cost data.
8. Evaluate hard constraints first: security policy, availability, error rate, and SLO thresholds.
9. Compare cost and performance only after the hard constraints pass.
10. Store experiment configuration, raw/aggregated measurements, artifacts, decision, and cleanup status.
11. Clean up the candidate environment in a finally-style path, and separately verify cleanup succeeded.
12. Recommend adoption only when the measured evidence supports it; otherwise reject or mark inconclusive.

## Measurement discipline
- Use equivalent traffic profiles and clearly state test duration and warm-up.
- Avoid comparing different regions, machine families, software versions, or background load without recording the confounder.
- Repeat noisy experiments where time/budget allows; report variance and confidence limitations.
- Do not infer savings from instance price alone; include relevant data transfer, storage, load balancer, NAT, and other recurring/usage costs where applicable.
- Separate estimated cost, forecast cost, and actual billing records.
- Do not fabricate measurements or claim production impact from a mock environment.

## Decision rules
- Security and SLO violations are hard rejection conditions, not tradeable score penalties.
- A candidate with insufficient data is inconclusive, not successful.
- Include a no-action option.
- Explain trade-offs and uncertainty. Never guarantee savings.
- Require human approval before production adoption.

## Required tests
- Test experiment state transitions and idempotent start/stop.
- Test workload configuration parity.
- Test candidate failure, timeout, cleanup failure, and partial resource creation.
- Test hard SLO rejection and inconclusive-data handling.
- Test that no production deployment occurs from experiment completion alone.

## Completion report
Include hypothesis, baseline/candidate configuration, workload profile, measurements, hard-gate results, cost assumptions, decision, uncertainty, and cleanup verification.
