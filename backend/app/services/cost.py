"""I06 / M06 / M07 - cost report, rightsizing and candidate comparison.

I06  monthly cost per resource and the total.
         infracost breakdown --path tfplan.json --format json
M06  recommend the smaller instance when average CPU is below 30% and used memory fits
     inside 70% of the candidate. Every recommendation carries the numbers behind it.
M07  baseline versus candidate: cost before, cost after, saving in percent.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

CPU_THRESHOLD_PCT = 30.0
MEMORY_FIT_PCT = 70.0


@dataclass
class CostReport:
    total_monthly_usd: float
    per_resource: dict[str, float] = field(default_factory=dict)
    currency: str = "USD"

    def as_dict(self) -> dict:
        return {
            "total_monthly_usd": round(self.total_monthly_usd, 2),
            "per_resource": self.per_resource,
            "currency": self.currency,
        }


def _to_float(value: object) -> float:
    if value is None:
        return 0.0
    if isinstance(value, int | float):
        return float(value)
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return 0.0


def _parse(payload: dict) -> CostReport:
    projects = payload.get("projects") or []
    per_resource: dict[str, float] = {}
    declared_total: float | None = None
    currency = str(payload.get("currency") or "USD")

    for project in projects:
        if not isinstance(project, dict):
            continue
        breakdown = project.get("breakdown") or {}
        for resource in breakdown.get("resources") or []:
            if not isinstance(resource, dict):
                continue
            name = str(
                resource.get("name")
                or resource.get("resourceType")
                or resource.get("type")
                or "unknown"
            )
            cost = resource.get("monthlyCost")
            if cost is None:
                cost = resource.get("totalMonthlyCost")
            per_resource[name] = round(_to_float(cost), 2)
        total = breakdown.get("totalMonthlyCost")
        if total not in (None, ""):
            declared_total = (declared_total or 0.0) + _to_float(total)

    total_monthly = declared_total if declared_total is not None else sum(per_resource.values())
    return CostReport(
        total_monthly_usd=round(total_monthly, 2),
        per_resource=per_resource,
        currency=currency,
    )


def breakdown(path: str | Path, *, timeout: int = 300, api_key: str | None = None) -> CostReport:
    """I06: run Infracost over a plan file or a Terraform directory.

    The API key comes from ``api_key`` when given (e.g. app settings),
    otherwise from the INFRACOST_API_KEY environment variable.
    """
    target = Path(path).expanduser().resolve()
    if not target.exists():
        raise FileNotFoundError(f"nothing to price at {target}")
    if shutil.which("infracost") is None:
        raise RuntimeError(
            "infracost is not installed. See https://www.infracost.io/docs/#quick-start"
        )
    if api_key is None:
        api_key = os.getenv("INFRACOST_API_KEY")
    if not api_key:
        raise RuntimeError(
            "INFRACOST_API_KEY is not set. Create a free key at "
            "https://dashboard.infracost.io and put it in .env"
        )

    # Pass the key via the subprocess environment so an explicitly given
    # api_key (e.g. from app settings, not the process env) reaches the binary.
    env = {**os.environ, "INFRACOST_API_KEY": api_key}
    try:
        proc = subprocess.run(
            ["infracost", "breakdown", "--path", str(target), "--format", "json"],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"infracost timed out after {timeout}s") from exc

    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-5:]
        raise RuntimeError("infracost failed: " + " | ".join(tail))

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("could not read infracost output as JSON") from exc

    return _parse(payload)


def compare(baseline: CostReport, candidate: CostReport) -> dict:
    """M07: cost before, cost after, and the saving in percent."""
    before = baseline.total_monthly_usd
    after = candidate.total_monthly_usd
    saving = round(before - after, 2)
    saving_pct = round((saving / before) * 100, 1) if before > 0 else 0.0
    return {
        "currency": candidate.currency,
        "before_monthly_usd": before,
        "after_monthly_usd": after,
        "saving_monthly_usd": saving,
        "saving_pct": saving_pct,
        "cheaper": saving > 0,
    }


def recommend(
    *,
    baseline_type: str,
    candidate_type: str,
    avg_cpu_pct: float,
    memory_fit_pct: float,
) -> dict:
    """M06: downsize only when CPU is low and memory still fits, and say why."""
    cpu_ok = avg_cpu_pct < CPU_THRESHOLD_PCT
    memory_ok = memory_fit_pct <= MEMORY_FIT_PCT
    downsize = cpu_ok and memory_ok

    triggers = {
        "avg_cpu_pct": round(avg_cpu_pct, 1),
        "cpu_threshold_pct": CPU_THRESHOLD_PCT,
        "cpu_rule_met": cpu_ok,
        "memory_fit_pct": round(memory_fit_pct, 1),
        "memory_threshold_pct": MEMORY_FIT_PCT,
        "memory_rule_met": memory_ok,
    }

    if downsize:
        reason = (
            f"average CPU {avg_cpu_pct:.1f}% is below {CPU_THRESHOLD_PCT:.0f}% and memory "
            f"fits at {memory_fit_pct:.1f}% of {candidate_type}"
        )
    elif not cpu_ok:
        reason = f"average CPU {avg_cpu_pct:.1f}% is above the {CPU_THRESHOLD_PCT:.0f}% threshold"
    else:
        reason = f"memory fits at {memory_fit_pct:.1f}%, above the {MEMORY_FIT_PCT:.0f}% limit"

    return {
        "recommendation": "downsize" if downsize else "keep",
        "from": baseline_type,
        "to": candidate_type if downsize else baseline_type,
        "reason": reason,
        "triggers": triggers,
    }
