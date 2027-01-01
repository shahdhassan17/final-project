
from pydantic import BaseModel, Field


class RequirementCreate(BaseModel):
    app_name: str = Field(
        min_length=2,
        max_length=100,
    )

    region: str

    expected_users: int = Field(gt=0)

    budget: float = Field(gt=0)


class RequirementUpdate(BaseModel):
    app_name: str = Field(
        min_length=2,
        max_length=100,
    )

    region: str

    expected_users: int = Field(gt=0)

    budget: float = Field(gt=0)


class RequirementResponse(RequirementCreate):
    id: int

    model_config = {
        "from_attributes": True
    }
