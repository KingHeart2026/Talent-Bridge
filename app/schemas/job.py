from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=10)
    location: str = Field(min_length=2, max_length=150)
    employment_type: str = Field(min_length=2, max_length=50)

    salary_min: Optional[int] = Field(default=None, ge=0)
    salary_max: Optional[int] = Field(default=None, ge=0)

    is_remote: bool = False


class JobUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=150)
    description: Optional[str] = Field(default=None, min_length=10)
    location: Optional[str] = Field(default=None, min_length=2, max_length=150)
    employment_type: Optional[str] = Field(default=None, min_length=2, max_length=50)

    salary_min: Optional[int] = Field(default=None, ge=0)
    salary_max: Optional[int] = Field(default=None, ge=0)

    is_remote: Optional[bool] = None
    status: Optional[Literal["open", "closed"]] = None


class JobResponse(BaseModel):
    id: int
    company_id: Optional[int]
    posted_by_user_id: int

    title: str
    description: str
    location: str
    employment_type: str

    salary_min: Optional[int]
    salary_max: Optional[int]

    is_remote: bool
    opportunity_type: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
