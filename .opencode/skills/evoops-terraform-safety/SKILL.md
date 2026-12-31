---
name: evoops-terraform-safety
description: Generate, modify, validate, review, or execute Terraform for EvoOps AWS infrastructure profiles. Use for HCL, Terraform plans, AWS resource changes, cost estimates, policy checks, and deployment safety.
---

# EvoOps Terraform and AWS Change Safety

## Non-negotiable rules
- Use only reviewed, allowlisted architecture profiles and Terraform modules defined by the project.
- The LLM may select a profile and propose validated variable values; it must not generate unrestricted arbitrary production HCL.
- Default to mock/local mode. Never silently switch to live AWS.
- Never apply or destroy real resources without explicit approval through the product workflow.
- Never use `-auto-approve`.
- Never let an approval apply to a different plan. Bind approval to a cryptographic hash of the exact saved plan artifact and relevant environment/context.
- If the plan changes, the approval is stale. Stop and request a new approval.
- Do not print secrets or place them in Terraform variables, plan summaries, logs, prompts, or source control.

## Required workflow
1. Read the architecture profile, current Terraform modules, provider constraints, backend configuration, and environment.
2. State assumptions: Terraform version, provider version, region, backend, workspace/environment, and expected blast radius.
3. Generate only profile inputs/configuration using reviewed templates/modules.
4. Run formatting and static validation (`terraform fmt -check`, `terraform validate`).
5. Run configured security and policy checks (for example Checkov and OPA/Conftest). Do not suppress findings without a documented reason.
6. Generate a saved plan artifact; inspect resource additions, changes, replacements, and deletions.
7. Estimate cost with Infracost where configured. Label estimates separately from forecasts and actual billed cost.
8. Produce a human-readable summary: resources affected, security findings, cost delta, assumptions, and risks.
9. Request approval tied to the exact plan hash.
10. Before apply, verify the artifact hash, target account/region/workspace, credentials scope, and approval status.
11. Apply only the exact approved plan artifact through the controlled runner.
12. Record command result, artifact reference, plan hash, actor, timestamp, and audit event.

## AWS-specific principles
- Prefer least-privilege IAM and narrowly scoped security groups.
- Avoid public ingress except explicitly required ports and documented justification.
- Prefer private database networking where feasible.
- Avoid NAT Gateways, Elastic IPs, and other recurring-cost resources unless requirements justify them.
- Encrypt state and remote storage; enable state locking where supported by the chosen backend.
- Do not hardcode account IDs, credentials, AMIs, or region-specific assumptions without configuration and validation.
- Use tags for project, environment, owner, and cost attribution.

## Recovery
- Terraform is not a transactional rollback system. Do not promise universal rollback.
- Preserve the last known-good configuration and state references.
- For failure, stop, capture logs/state/plan evidence, assess partial changes, and prepare a reviewed recovery plan.
- Stateful data recovery requires independent backup/restore procedures.
- Never run destroy as an automatic response to an apply failure.

## Required tests
- Test profile allowlisting and rejection of unknown resource types/variables.
- Test policy violations, public exposure, excessive IAM, and invalid network paths.
- Test stale plan approval and wrong account/region/workspace.
- Test failed plan/apply and interrupted execution using mocks or disposable sandboxes.
- Test that mock mode never invokes live AWS operations.

## Completion report
Include plan summary, resource impact, cost estimate assumptions, security/policy results, approval state, exact validation commands, and recovery considerations.
