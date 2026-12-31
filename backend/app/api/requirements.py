from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.requirements import Requirement
from app.schemas.requirements import (
    RequirementCreate,
    RequirementResponse,
)


router = APIRouter(
    prefix="/requirements",
    tags=["Requirements"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Create a new requirement
@router.post(
    "/",
    response_model=RequirementResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_requirement(
    requirement: RequirementCreate,
    db: Session = Depends(get_db),
):
    db_requirement = Requirement(
        app_name=requirement.app_name,
        region=requirement.region,
        expected_users=requirement.expected_users,
        budget=requirement.budget,
    )

    db.add(db_requirement)
    db.commit()
    db.refresh(db_requirement)

    return db_requirement


# Get all requirements
@router.get(
    "/",
    response_model=list[RequirementResponse],
)
def get_requirements(
    db: Session = Depends(get_db),
):
    statement = select(Requirement)
    requirements = db.scalars(statement).all()

    return requirements


# Get a requirement by ID
@router.get(
    "/{requirement_id}",
    response_model=RequirementResponse,
)
def get_requirement(
    requirement_id: int,
    db: Session = Depends(get_db),
):
    requirement = db.get(Requirement, requirement_id)

    if requirement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Requirement with ID {requirement_id} not found",
        )

    return requirement

