from pydantic import BaseModel, Field


class QuizCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    course_id: int
    is_published: bool = False


class QuizResponse(BaseModel):
    id: int
    title: str
    description: str | None
    course_id: int
    is_published: bool

    class Config:
        from_attributes = True