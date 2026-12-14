from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class AssignmentSubmissionResponse(BaseModel):
    id: int
    assignment_id: int
    student_id: int
    file_name: str
    submitted_at: datetime
    marks_obtained: Optional[float] = None
    feedback: Optional[str] = None
    reviewed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class AssignmentReview(BaseModel):
    marks_obtained: float = Field(ge=0)
    feedback: Optional[str] = Field(
        default=None,
        max_length=5000
    )

class InstructorAssignmentSubmissionResponse(BaseModel):
    id: int
    assignment_id: int
    student_id: int
    student_name: str
    student_email: str
    file_name: str
    submitted_at: datetime
    marks_obtained: Optional[float] = None
    feedback: Optional[str] = None
    reviewed_at: Optional[datetime] = None

class StudentAssignmentSubmissionResponse(BaseModel):
    id: int
    assignment_id: int
    student_id: int
    file_name: str
    submitted_at: datetime
    marks_obtained: Optional[float] = None
    feedback: Optional[str] = None
    reviewed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
