from pydantic import BaseModel, Field, ConfigDict

class CandidateProfileCreate(BaseModel):
    headline: str | None = Field(default=None, max_length=200)
    years_experience: int = Field(default=0, ge=0, le=60)
    location: str | None = Field(default=None,max_length=150)

class CandidateProfileResponse(BaseModel):
    id : int
    user_id: int
    headline: str | None
    years_experience: int
    location: str | None
    cv_path: str | None
    model_config = ConfigDict(from_attributes=True)