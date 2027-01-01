"""I05 - security report.

Run Checkov over a Terraform directory or a saved plan and return a pass/fail verdict
with reasons.

    checkov -d infra/terraform -o json
    checkov -f main.tf --framework terraform -o json
    checkov -f tfplan.json --framework terraform_plan -o json

Only the check IDs listed in CHECKOV_BLOCKING_CHECKS block a plan (for example SSH open
to 0.0.0.0/0). Everything else is reported as a warning. If Checkov cannot parse the
target at all, the report fails closed: an unreadable plan must never pass a gate.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

DEFAULT_BLOCKING = ("CKV_AWS_24", "CKV_AWS_25", "CKV_AWS_20")


@dataclass(frozen=True)
class Finding:
    check_id: str
    check_name: str
    resource: str = ""
    file_path: str = ""
    guideline: str = ""


@dataclass
class SecurityReport:
    passed: bool
    blocking: list[Finding] = field(default_factory=list)
    warnings: list[Finding] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)
    passed_count: int = 0
    failed_count: int = 0

    def as_dict(self) -> dict:
        return {
            "passed": self.passed,
            "blocking": [asdict(f) for f in self.blocking],
            "warnings": [asdict(f) for f in self.warnings],
            "reasons": self.reasons,
            "passed_count": self.passed_count,
            "failed_count": self.failed_count,
        }


def blocking_ids() -> tuple[str, ...]:
    """Check IDs that block a plan, from CHECKOV_BLOCKING_CHECKS."""
    raw = os.getenv("CHECKOV_BLOCKING_CHECKS")
    if not raw:
        return DEFAULT_BLOCKING
    ids = tuple(part.strip() for part in raw.split(",") if part.strip())
    return ids or DEFAULT_BLOCKING


def _command(target: Path) -> list[str]:
    if target.is_dir():
        return ["checkov", "-d", str(target), "-o", "json"]
    if target.suffix == ".tf":
        # A single HCL file is scanned with the terraform framework.
        # (The plan framework on raw HCL finds nothing and would pass
        # silently — verified by a real scan smoke test.)
        return [
            "checkov",
            "-f",
            str(target),
            "--framework",
            "terraform",
            "-o",
            "json",
        ]
    # Anything else is treated as a saved plan JSON, which needs the
    # terraform_plan framework explicitly.
    return [
        "checkov",
        "-f",
        str(target),
        "--framework",
        "terraform_plan",
        "-o",
        "json",
    ]


def _findings_from(results: dict) -> tuple[list[Finding], int]:
    findings: list[Finding] = []
    for item in results.get("failed_checks") or []:
        findings.append(
            Finding(
                check_id=str(item.get("check_id", "")),
                check_name=str(item.get("check_name", "")),
                resource=str(item.get("resource", "")),
                file_path=str(item.get("file_path", "")),
                guideline=str(item.get("guideline") or ""),
            )
        )
    passed_count = len(results.get("passed_checks") or [])
    return findings, passed_count


def _parse(payload: object) -> tuple[list[Finding], int, int]:
    """Return (findings, passed_count, parsing_errors) for any Checkov output shape."""
    blocks = payload if isinstance(payload, list) else [payload]
    findings: list[Finding] = []
    passed_count = 0
    parsing_errors = 0
    for block in blocks:
        if not isinstance(block, dict):
            continue
        results = block.get("results")
        if isinstance(results, dict):
            found, passed = _findings_from(results)
            findings.extend(found)
            passed_count += passed
            parsing_errors += len(results.get("parsing_errors") or [])
        elif "failed" in block:
            # Compact shape Checkov emits when nothing was scanned.
            parsing_errors += int(block.get("parsing_errors") or 0)
    return findings, passed_count, parsing_errors


def run(
    target: str | Path,
    *,
    blocking: tuple[str, ...] | None = None,
    timeout: int = 300,
) -> SecurityReport:
    """Return the security verdict for a Terraform directory, a single
    .tf file, or a saved plan file."""
    path = Path(target).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"nothing to scan at {path}")
    if shutil.which("checkov") is None:
        raise RuntimeError(
            "checkov is not installed. Install the checkov binary (see CONTRIBUTING.md)."
        )

    blocking_set = set(blocking or blocking_ids())
    try:
        proc = subprocess.run(
            _command(path),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"checkov timed out after {timeout}s") from exc

    # Checkov exits 1 when it finds failures; that is a result, not an error.
    if proc.returncode not in (0, 1):
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-5:]
        raise RuntimeError("checkov failed: " + " | ".join(tail))

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        tail = (proc.stderr or "").strip().splitlines()[-5:]
        raise RuntimeError("could not read checkov output: " + " | ".join(tail)) from exc

    findings, passed_count, parsing_errors = _parse(payload)
    blocking_findings = [f for f in findings if f.check_id in blocking_set]
    warnings = [f for f in findings if f.check_id not in blocking_set]

    reasons = [
        f"{f.check_id}: {f.check_name}" + (f" ({f.resource})" if f.resource else "")
        for f in blocking_findings
    ]
    if parsing_errors:
        reasons.append(f"checkov could not parse {parsing_errors} file(s) in {path}")

    return SecurityReport(
        passed=not blocking_findings and not parsing_errors,
        blocking=blocking_findings,
        warnings=warnings,
        reasons=reasons or ["no blocking findings"],
        passed_count=passed_count,
        failed_count=len(findings),
    )
