from typing import Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime

class AdminCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class AdminStatusUpdate(BaseModel):
    is_active: bool


class AdminResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class CompanyVerification(BaseModel):
    verification_status: Literal["approved", "rejected"]
    rejection_reason: str | None = Field(default=None, max_length=2000)


class CompanyAdminResponse(BaseModel):
    id: int
    owner_id: int
    owner_name: str
    owner_email: EmailStr
    name: str | None
    description: str | None
    is_verified: bool
    verification_status: str
    rejection_reason: str | None
    reviewed_by: int | None
    reviewed_at: datetime | None
    model_config = ConfigDict(from_attributes=True)


class ServiceModerationRequest(BaseModel):
    status: Literal["approved", "rejected"]
    rejection_reason: str | None = Field(default=None, max_length=2000)


class ServiceAdminResponse(BaseModel):
    id: int
    title: str
    description: str
    category: str
    location: str
    price: str | None
    status: str
    rejection_reason: str | None
    reviewed_by: int | None
    reviewed_at: datetime | None
    owner_id: int
    owner_name: str
    owner_email: EmailStr
    created_at: datetime | None
    model_config = ConfigDict(from_attributes=True)
