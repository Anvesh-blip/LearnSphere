
from pydantic import BaseModel, ConfigDict


class AnswerSubmission(BaseModel):
    question_id: int
    selected_answer: str


class QuizSubmission(BaseModel):
    answers: list[AnswerSubmission]


class AttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    quiz_id: int
    score: int
    total_questions: int


class AnswerReview(BaseModel):
    question_id: int
    question_text: str
    selected_answer: str
    correct_answer: str
    is_correct: bool


class QuizReviewResponse(BaseModel):
    attempt_id: int
    quiz_id: int
    student_id: int
    score: int
    total_questions: int
    answers: list[AnswerReview]
