from pydantic import BaseModel, Field


class CourseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10)
    price: float = Field(default=0.0, ge=0)


class CourseResponse(BaseModel):
    id: int
    title: str
    description: str
    price: float
    is_published: bool
    instructor_id: int

    class Config:
        from_attributes = True

class CourseUpdate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10)
    price: float = Field(ge=0)