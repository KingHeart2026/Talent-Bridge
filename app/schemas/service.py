from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field, ConfigDict


class ServiceCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=10)
    category: str = Field(min_length=2, max_length=100)
    location: str = Field(min_length=2, max_length=150)
    price: Optional[str] = Field(default=None, max_length=100)


class ServiceUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=150)
    description: Optional[str] = Field(default=None, min_length=10)
    category: Optional[str] = Field(default=None, min_length=2, max_length=100)
    location: Optional[str] = Field(default=None, min_length=2, max_length=150)
    price: Optional[str] = Field(default=None, max_length=100)


class ServiceResponse(BaseModel):
    id: int
    title: str
    description: str
    category: str
    location: str
    price: Optional[str]
    status: str
    owner_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ServiceApplicationCreate(BaseModel):
    message: Optional[str] = Field(default=None, max_length=1000)


class ServiceApplicationResponse(BaseModel):
    id: int
    service_id: int
    candidate_id: int
    message: Optional[str]
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ServiceApplicantProfileResponse(BaseModel):
    headline: Optional[str] = None
    years_experience: int = 0
    location: Optional[str] = None
    cv_available: bool = False


class ServiceApplicationDetailResponse(BaseModel):
    id: int
    service_id: int
    candidate_id: int
    message: Optional[str] = None
    status: str
    created_at: datetime

    applicant_name: str
    applicant_email: str
    applicant_profile: ServiceApplicantProfileResponse

    model_config = ConfigDict(from_attributes=True)



class ServiceApplicationStatusUpdate(BaseModel):
    status: Literal["pending", "accepted", "rejected"]
