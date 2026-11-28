from pydantic import BaseModel, Field
from typing import Optional


class LessonCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    content: Optional[str] = None
    video_url: Optional[str] = None
    order: int = Field(gt=0)


class LessonResponse(BaseModel):
    id: int
    title: str
    content: Optional[str]
    video_url: Optional[str]
    order: int
    course_id: int

    class Config:
        from_attributes = True