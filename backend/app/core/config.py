"""Minimal application settings (infrastructure track).

Deliberately tiny: just the mock/live safety switches the infrastructure
work needs. The backend track owns extending this (database, auth, ...)
per spec §4.2 — replace or expand freely.

Defaults are safe by construction: mock AWS, mock LLM, and Terraform
auto-approve off. Live mode requires explicit environment opt-in.
Secrets (e.g. ``infracost_api_key``) live here only as settings; they are
never returned by the API or included in logs/dashboards.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "local"
    aws_region: str = "eu-north-1"
    aws_use_mock: bool = True
    terraform_workdir: Path = Path("infra/generated")
    terraform_auto_approve: bool = False
    infracost_api_key: str = ""
    llm_provider: str = "mock"

    def adapter_modes(self) -> dict[str, object]:
        """Mode labels safe to expose via GET /api/v1/version (no secrets)."""
        return {
            "aws": "mock" if self.aws_use_mock else "live",
            "llm": self.llm_provider,
            "terraform_auto_approve": self.terraform_auto_approve,
        }


def get_settings() -> Settings:
    """FastAPI dependency: construct settings from the environment."""
    return Settings()
