"""Settings defaults must be mock-safe, and /api/v1/version must not leak secrets."""

from app.core.config import Settings
from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

_ENV_KEYS = [
    "APP_ENV",
    "AWS_REGION",
    "AWS_USE_MOCK",
    "TERRAFORM_WORKDIR",
    "TERRAFORM_AUTO_APPROVE",
    "INFRACOST_API_KEY",
    "LLM_PROVIDER",
]


def _clear_env(monkeypatch):
    for key in _ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_defaults_are_mock_and_safe(monkeypatch):
    _clear_env(monkeypatch)

    settings = Settings(_env_file=None)

    assert settings.aws_use_mock is True
    assert settings.terraform_auto_approve is False
    assert settings.llm_provider == "mock"
    assert settings.aws_region == "eu-north-1"
    assert settings.infracost_api_key == ""
    assert settings.adapter_modes() == {
        "aws": "mock",
        "llm": "mock",
        "terraform_auto_approve": False,
    }


def test_live_mode_requires_explicit_env_opt_in(monkeypatch):
    _clear_env(monkeypatch)
    monkeypatch.setenv("AWS_USE_MOCK", "false")

    settings = Settings(_env_file=None)

    assert settings.aws_use_mock is False
    assert settings.adapter_modes()["aws"] == "live"


def test_version_endpoint_reports_modes_without_secrets(monkeypatch):
    _clear_env(monkeypatch)
    monkeypatch.setenv("INFRACOST_API_KEY", "test-secret-value")

    response = client.get("/api/v1/version")

    assert response.status_code == 200
    body = response.json()
    assert body["version"] == "0.1.0"
    assert body["adapter_modes"]["aws"] == "mock"
    assert body["adapter_modes"]["terraform_auto_approve"] is False
    assert "test-secret-value" not in response.text
    assert "infracost_api_key" not in response.text
