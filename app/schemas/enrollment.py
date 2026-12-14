
from pydantic import BaseModel, ConfigDict
from datetime import datetime

from app.schemas.course import CourseResponse


class EnrollmentCreate(BaseModel):
    course_id: int


class EnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    course_id: int
    enrolled_at: datetime
    course: CourseResponse
