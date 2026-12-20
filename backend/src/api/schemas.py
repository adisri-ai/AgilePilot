from pydantic import BaseModel, Field


class CreateRunRequest(BaseModel):
    prd_text: str = Field(..., min_length=10)