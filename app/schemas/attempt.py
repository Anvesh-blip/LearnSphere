from pydantic import BaseModel


class AnswerSubmission(BaseModel):
    question_id: int
    selected_answer: str


class QuizSubmission(BaseModel):
    answers: list[AnswerSubmission]


class AttemptResponse(BaseModel):
    id: int
    student_id: int
    quiz_id: int
    score: int
    total_questions: int

    class Config:
        from_attributes = True