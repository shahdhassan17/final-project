"""Infracost service tests with a fake subprocess — no real infracost run."""

import json
import subprocess

import pytest
from app.services import cost


def _completed(payload, returncode=0, stderr=""):
    return subprocess.CompletedProcess(
        args=["infracost"],
        returncode=returncode,
        stdout=json.dumps(payload) if payload is not None else "",
        stderr=stderr,
    )


def _payload(total="not-declared"):
    breakdown = {
        "resources": [
            {"name": "aws_instance.app", "monthlyCost": "12.345"},
            {"name": "aws_ebs_volume.data", "monthlyCost": "2,000.00"},
            {"name": "aws_something.free", "monthlyCost": None},
        ]
    }
    if total != "not-declared":
        breakdown["totalMonthlyCost"] = total
    return {"currency": "USD", "projects": [{"breakdown": breakdown}]}


@pytest.fixture
def fake_infracost(monkeypatch, tmp_path):
    """Replace shutil.which/subprocess.run; returns a calls recorder."""
    calls = []

    def fake_run(cmd, capture_output=None, text=None, timeout=None, env=None):
        calls.append(cmd)
        fake_run.envs.append(env)
        fake_run.handler(cmd)
        return fake_run.result

    monkeypatch.setattr(cost.shutil, "which", lambda name: "/fake/infracost")
    monkeypatch.setattr(cost.subprocess, "run", fake_run)
    monkeypatch.setenv("INFRACOST_API_KEY", "test-key")
    fake_run.calls = calls
    fake_run.envs = []
    fake_run.handler = lambda cmd: None
    fake_run.result = _completed(_payload())
    target = tmp_path / "tfplan.json"
    target.write_text("{}")
    fake_run.target = target
    return fake_run


def test_breakdown_sums_resources_when_no_declared_total(fake_infracost):
    report = cost.breakdown(fake_infracost.target)

    assert report.as_dict() == {
        "total_monthly_usd": 2012.35,
        "per_resource": {
            "aws_instance.app": 12.35,
            "aws_ebs_volume.data": 2000.0,
            "aws_something.free": 0.0,
        },
        "currency": "USD",
    }
    assert fake_infracost.calls[0] == [
        "infracost",
        "breakdown",
        "--path",
        str(fake_infracost.target.resolve()),
        "--format",
        "json",
    ]


def test_breakdown_prefers_declared_total(fake_infracost):
    fake_infracost.result = _completed(_payload(total="99.999"))

    report = cost.breakdown(fake_infracost.target)

    assert report.total_monthly_usd == 100.0


def test_missing_api_key_fails_before_running(monkeypatch, fake_infracost):
    monkeypatch.delenv("INFRACOST_API_KEY", raising=False)

    with pytest.raises(RuntimeError, match="INFRACOST_API_KEY is not set"):
        cost.breakdown(fake_infracost.target)
    with pytest.raises(RuntimeError, match="INFRACOST_API_KEY is not set"):
        cost.breakdown(fake_infracost.target, api_key="")
    assert fake_infracost.calls == []


def test_explicit_api_key_overrides_env(monkeypatch, fake_infracost):
    monkeypatch.delenv("INFRACOST_API_KEY", raising=False)

    report = cost.breakdown(fake_infracost.target, api_key="from-settings")

    assert report.currency == "USD"
    # The explicit key must reach the subprocess environment, since the
    # binary itself reads INFRACOST_API_KEY from there.
    assert fake_infracost.envs[0]["INFRACOST_API_KEY"] == "from-settings"


def test_timeout_and_failure_are_reported(fake_infracost):
    def boom(cmd):
        raise subprocess.TimeoutExpired(cmd="infracost", timeout=7)

    fake_infracost.handler = boom
    with pytest.raises(RuntimeError, match="timed out after 7s"):
        cost.breakdown(fake_infracost.target, timeout=7)

    fake_infracost.handler = lambda cmd: None
    fake_infracost.result = _completed(None, returncode=1, stderr="boom\nbad args")
    with pytest.raises(RuntimeError, match="infracost failed"):
        cost.breakdown(fake_infracost.target)


def test_missing_binary_and_missing_target(monkeypatch, fake_infracost, tmp_path):
    monkeypatch.setattr(cost.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="infracost is not installed"):
        cost.breakdown(fake_infracost.target)

    with pytest.raises(FileNotFoundError):
        cost.breakdown(tmp_path / "does-not-exist")


def test_compare_reports_saving():
    before = cost.CostReport(total_monthly_usd=100.0)
    after = cost.CostReport(total_monthly_usd=80.0)

    result = cost.compare(before, after)

    assert result["saving_monthly_usd"] == 20.0
    assert result["saving_pct"] == 20.0
    assert result["cheaper"] is True


def test_recommend_downsize_rules():
    downsize = cost.recommend(
        baseline_type="t3.large",
        candidate_type="t3.medium",
        avg_cpu_pct=12.0,
        memory_fit_pct=40.0,
    )
    assert downsize["recommendation"] == "downsize"
    assert downsize["to"] == "t3.medium"

    hot_cpu = cost.recommend(
        baseline_type="t3.large",
        candidate_type="t3.medium",
        avg_cpu_pct=55.0,
        memory_fit_pct=40.0,
    )
    assert hot_cpu["recommendation"] == "keep"
    assert hot_cpu["triggers"]["cpu_rule_met"] is False

    tight_memory = cost.recommend(
        baseline_type="t3.large",
        candidate_type="t3.medium",
        avg_cpu_pct=10.0,
        memory_fit_pct=85.0,
    )
    assert tight_memory["recommendation"] == "keep"
    assert tight_memory["triggers"]["memory_rule_met"] is False
