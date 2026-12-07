from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

ApplicationStage = Literal[
    "pending",
    "reviewing",
    "shortlisted",
    "interview",
    "offered",
    "rejected",
    "hired",
    "withdrawn"
]


class ApplicationCreate(BaseModel):
    cover_letter: str | None = Field(
        default=None,
        max_length=3000
    )


class ApplicationStageUpdate(BaseModel):
    status: ApplicationStage


class ApplicationNoteCreate(BaseModel):
    note: str = Field(
        min_length=1,
        max_length=100
    )


class ApplicationResponse(BaseModel):
    id: int
    candidate_id: int
    job_id: int
    cover_letter: str | None
    status: str
    applied_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApplicationDetailResponse(ApplicationResponse):
    cv_path: str | None = None
    note_for_awarness: str | None = None


class JobApplicantProfileResponse(BaseModel):
    headline: str | None = None
    years_experience: int = 0
    location: str | None = None
    cv_available: bool = False


class JobApplicantResponse(ApplicationResponse):
    applicant_name: str
    applicant_email: str
    applicant_profile: JobApplicantProfileResponse

