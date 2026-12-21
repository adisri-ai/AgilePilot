from pydantic import BaseModel, Field


class CreateRunRequest(BaseModel):
    prd_text: str = Field(..., min_length=10)


class UpdateStoryRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    acceptance_criteria: list[str] | None = None
    final_points: int | None = Field(default=None, ge=1, le=21)