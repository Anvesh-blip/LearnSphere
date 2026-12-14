
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class LessonCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)

    content: Optional[str] = None

    video_url: Optional[str] = None

    pdf_url: Optional[str] = Field(
        default=None,
        max_length=1000
    )

    pdf_filename: Optional[str] = Field(
        default=None,
        max_length=255
    )

    order: int = Field(gt=0)


class LessonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: Optional[str]
    video_url: Optional[str]
    pdf_url: Optional[str]
    pdf_filename: Optional[str]
    order: int
    course_id: int
