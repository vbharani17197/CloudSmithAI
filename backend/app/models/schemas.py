from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = ""


class ChatRequest(BaseModel):
    project_id: str
    message: str = Field(min_length=1)


class GenerateRequest(BaseModel):
    project_id: str
    message: str = Field(min_length=1)
