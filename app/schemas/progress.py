
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class ProgressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    lesson_id: int
    is_completed: bool
    completed_at: Optional[datetime]
    created_at: datetime


class CourseProgressResponse(BaseModel):
    course_id: int
    total_lessons: int
    completed_lessons: int
    completion_percentage: float
