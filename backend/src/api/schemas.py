from pydantic import BaseModel, Field


class CreateRunRequest(BaseModel):
    prd_text: str = Field(..., min_length=10)


class UpdateStoryRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    acceptance_criteria: list[str] | None = None
    final_points: int | None = Field(default=None, ge=1, le=21)
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., min_length=2)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class CreateProjectRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str = ""