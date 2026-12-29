"""EvoOps backend.

Placeholder app. The backend owner adds the real endpoints here:
  POST /requirements            (I01)
  POST /plans/{id}/approve      (I07)
  POST /plans/{id}/reject       (I07)
"""

from fastapi import FastAPI

app = FastAPI(title="EvoOps", version="0.1.0")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
