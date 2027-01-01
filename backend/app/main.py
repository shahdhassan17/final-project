
from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from app.api.requirements import router as requirements_router
from app.db.session import Base, engine
from app.models.requirements import Requirement  # noqa: F401

app = FastAPI(
    title="EvoOps API",
    description="Backend API for the EvoOps platform",
    version="0.1.0",
)

Base.metadata.create_all(bind=engine)

app.include_router(requirements_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to EvoOps API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok",
    }


@app.get("/health/db")
def database_health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
        }

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        ) from exc
