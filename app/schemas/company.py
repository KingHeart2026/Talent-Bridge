from pydantic import BaseModel, Field, ConfigDict

class CompanyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = None

class CompanyResponse(BaseModel):
    id: int
    name: str | None
    description: str | None
    is_verified: bool

    model_config = ConfigDict(from_attributes=True)
