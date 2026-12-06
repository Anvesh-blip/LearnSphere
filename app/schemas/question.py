
from pydantic import BaseModel, Field, ConfigDict


class QuestionCreate(BaseModel):
    question_text: str = Field(min_length=5)

    option_a: str
    option_b: str
    option_c: str
    option_d: str

    correct_answer: str = Field(pattern="^[A-D]$")


class QuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question_text: str

    option_a: str
    option_b: str
    option_c: str
    option_d: str

    quiz_id: int
