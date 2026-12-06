
from pydantic import BaseModel, Field, ConfigDict


class QuizCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    course_id: int
    is_published: bool = False


class QuizResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    course_id: int
    is_published: bool
