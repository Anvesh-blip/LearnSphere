
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, UniqueConstraint, CheckConstraint

from app.db.database import Base


class AttemptAnswer(Base):
    __tablename__ = "attempt_answers"
    __table_args__ = (
        UniqueConstraint(
            "attempt_id",
            "question_id",
            name="unique_attempt_question"
        ),
        CheckConstraint(
            "selected_answer IN ('A', 'B', 'C', 'D')",
            name="valid_selected_answer"
        ),
        CheckConstraint(
            "correct_answer IN ('A', 'B', 'C', 'D')",
            name="valid_attempt_correct_answer"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    attempt_id = Column(
        Integer,
        ForeignKey("attempts.id"),
        nullable=False
    )

    question_id = Column(
        Integer,
        ForeignKey("questions.id"),
        nullable=False
    )

    selected_answer = Column(String(1), nullable=False)

    correct_answer = Column(String(1), nullable=False)

    is_correct = Column(Boolean, nullable=False)
