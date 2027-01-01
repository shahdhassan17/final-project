"""Checkov service tests with a fake subprocess — no real checkov run.

Covers the safety invariants: blocking findings fail the report,
warnings do not, and an unparseable target fails closed.
"""

import json
import subprocess

import pytest
from app.services import security


def _completed(payload, returncode=0):
    return subprocess.CompletedProcess(
        args=["checkov"],
        returncode=returncode,
        stdout=json.dumps(payload),
        stderr="",
    )


def _payload(failed=(), passed=(), parsing_errors=()):
    return {
        "results": {
            "passed_checks": [{"check_id": cid} for cid in passed],
            "failed_checks": [
                {
                    "check_id": cid,
                    "check_name": "test check",
                    "resource": "aws_instance.example",
                    "file_path": "main.tf",
                    "guideline": "",
                }
                for cid in failed
            ],
            "parsing_errors": list(parsing_errors),
        }
    }


@pytest.fixture
def fake_checkov(monkeypatch):
    """Replace shutil.which/subprocess.run; returns a calls recorder."""
    calls = []

    def fake_run(cmd, capture_output=None, text=None, timeout=None):
        calls.append(cmd)
        fake_run.handler(cmd)
        return fake_run.result

    monkeypatch.setattr(security.shutil, "which", lambda name: "/fake/checkov")
    monkeypatch.setattr(security.subprocess, "run", fake_run)
    monkeypatch.delenv("CHECKOV_BLOCKING_CHECKS", raising=False)
    fake_run.calls = calls
    fake_run.handler = lambda cmd: None
    fake_run.result = _completed(_payload())
    return fake_run


def test_clean_scan_passes(fake_checkov, tmp_path):
    target = tmp_path / "tf"
    target.mkdir()
    fake_checkov.result = _completed(_payload(passed=["CKV_AWS_1", "CKV_AWS_2"]))

    report = security.run(target)

    assert report.passed is True
    assert report.reasons == ["no blocking findings"]
    assert report.passed_count == 2
    assert report.failed_count == 0
    # Directory targets use -d without a framework pin.
    assert fake_checkov.calls[0] == ["checkov", "-d", str(target.resolve()), "-o", "json"]


def test_blocking_finding_fails_but_warning_does_not_block_alone(fake_checkov, tmp_path):
    target = tmp_path / "tfplan.json"
    target.write_text("{}")
    fake_checkov.result = _completed(
        _payload(failed=["CKV_AWS_24", "CKV_AWS_9999"], passed=["CKV_AWS_1"]),
        returncode=1,  # checkov exits 1 when it finds failures
    )

    report = security.run(target)

    assert report.passed is False
    assert [f.check_id for f in report.blocking] == ["CKV_AWS_24"]
    assert [f.check_id for f in report.warnings] == ["CKV_AWS_9999"]
    assert report.blocking[0].resource == "aws_instance.example"
    assert any("CKV_AWS_24" in reason for reason in report.reasons)
    assert report.failed_count == 2
    # Saved-plan targets must pin the terraform_plan framework.
    assert fake_checkov.calls[0] == [
        "checkov",
        "-f",
        str(target.resolve()),
        "--framework",
        "terraform_plan",
        "-o",
        "json",
    ]


def test_tf_file_target_uses_terraform_framework(fake_checkov, tmp_path):
    target = tmp_path / "main.tf"
    target.write_text('resource "aws_security_group" "bad" {}')
    fake_checkov.result = _completed(_payload(failed=["CKV_AWS_24"]), returncode=1)

    report = security.run(target)

    assert report.passed is False
    # A raw .tf file must use the terraform framework; the plan framework
    # on HCL finds nothing and would silently pass.
    assert fake_checkov.calls[0] == [
        "checkov",
        "-f",
        str(target.resolve()),
        "--framework",
        "terraform",
        "-o",
        "json",
    ]


def test_unparseable_target_fails_closed(fake_checkov, tmp_path):
    target = tmp_path / "tf"
    target.mkdir()
    fake_checkov.result = _completed(_payload(parsing_errors=["bad.tf"]))

    report = security.run(target)

    assert report.passed is False
    assert any("could not parse" in reason for reason in report.reasons)


def test_compact_empty_scan_shape_fails_closed(fake_checkov, tmp_path):
    target = tmp_path / "tf"
    target.mkdir()
    fake_checkov.result = _completed([{"failed": 0, "parsing_errors": 2}])

    report = security.run(target)

    assert report.passed is False


def test_custom_blocking_ids_override_default(fake_checkov, tmp_path):
    target = tmp_path / "tf"
    target.mkdir()
    fake_checkov.result = _completed(_payload(failed=["CKV_AWS_24"]))

    report = security.run(target, blocking=("CKV_CUSTOM_ONLY",))

    # CKV_AWS_24 is only a warning under the caller's blocking list.
    assert report.passed is True
    assert [f.check_id for f in report.warnings] == ["CKV_AWS_24"]


def test_timeout_is_reported(fake_checkov, tmp_path):
    target = tmp_path / "tf"
    target.mkdir()

    def boom(cmd):
        raise subprocess.TimeoutExpired(cmd="checkov", timeout=5)

    fake_checkov.handler = boom

    with pytest.raises(RuntimeError, match="timed out"):
        security.run(target, timeout=5)


def test_nonstandard_exit_code_is_an_error(fake_checkov, tmp_path):
    target = tmp_path / "tf"
    target.mkdir()
    fake_checkov.result = subprocess.CompletedProcess(
        args=["checkov"], returncode=2, stdout="", stderr="usage error"
    )

    with pytest.raises(RuntimeError, match="checkov failed"):
        security.run(target)


def test_missing_binary_and_missing_target(monkeypatch, tmp_path):
    fake_checkov_missing = monkeypatch.setattr(security.shutil, "which", lambda name: None)
    del fake_checkov_missing

    target = tmp_path / "tf"
    target.mkdir()
    with pytest.raises(RuntimeError, match="checkov is not installed"):
        security.run(target)

    with pytest.raises(FileNotFoundError):
        security.run(tmp_path / "does-not-exist")


def test_blocking_ids_from_env(monkeypatch):
    monkeypatch.setenv("CHECKOV_BLOCKING_CHECKS", " CKV_A , CKV_B ")
    assert security.blocking_ids() == ("CKV_A", "CKV_B")

    monkeypatch.delenv("CHECKOV_BLOCKING_CHECKS")
    assert security.blocking_ids() == security.DEFAULT_BLOCKING
