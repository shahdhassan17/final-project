"""EvoOps backend.

Minimal stub from the infrastructure track: health + version only.
The backend owner adds the real /api/v1 resource endpoints here
(projects, requirements, executions, approvals — spec §6), database
persistence, and wiring for the services under app/services/.
"""

from typing import Annotated

from fastapi import Depends, FastAPI

from app.core.config import Settings, get_settings

app = FastAPI(title="EvoOps", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/v1/version")
def version(settings: Annotated[Settings, Depends(get_settings)]) -> dict:
    return {"version": app.version, "adapter_modes": settings.adapter_modes()}
