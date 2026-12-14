
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AssignmentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5)
    due_date: datetime
    max_marks: float = Field(gt=0)


class AssignmentResponse(BaseModel):
    id: int
    title: str
    description: str
    due_date: datetime
    max_marks: float
    course_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
