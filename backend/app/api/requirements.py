from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.requirements import Requirement
from app.schemas.requirements import (
    RequirementCreate,
    RequirementResponse,
    RequirementUpdate,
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
    db: Annotated[Session, Depends(get_db)],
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
    db: Annotated[Session, Depends(get_db)],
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
    db: Annotated[Session, Depends(get_db)],
):
    requirement = db.get(Requirement, requirement_id)

    if requirement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Requirement with ID {requirement_id} not found",
        )

    return requirement


# Update an existing requirement
@router.put(
    "/{requirement_id}",
    response_model=RequirementResponse,
)
def update_requirement(
    requirement_id: int,
    requirement_data: RequirementUpdate,
    db: Annotated[Session, Depends(get_db)],
):
    requirement = db.get(Requirement, requirement_id)

    if requirement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Requirement with ID {requirement_id} not found",
        )

    requirement.app_name = requirement_data.app_name
    requirement.region = requirement_data.region
    requirement.expected_users = requirement_data.expected_users
    requirement.budget = requirement_data.budget

    db.commit()
    db.refresh(requirement)

    return requirement

# Delete an existing requirement
@router.delete(
    "/{requirement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_requirement(
    requirement_id: int,
    db: Annotated[Session, Depends(get_db)],
):
    requirement = db.get(Requirement, requirement_id)

    if requirement is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Requirement with ID {requirement_id} not found",
        )

    db.delete(requirement)
    db.commit()

    return None