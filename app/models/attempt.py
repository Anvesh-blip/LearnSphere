from sqlalchemy import Column, Integer, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.sql import func

from app.db.database import Base


class Attempt(Base):
    __tablename__ = "attempts"
    __table_args__ = (
        CheckConstraint(
            "score >= 0 AND score <= total_questions",
            name="valid_attempt_score"
        ),
        CheckConstraint(
            "total_questions > 0",
            name="positive_total_questions"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)

    score = Column(Integer, nullable=False)

    total_questions = Column(Integer, nullable=False)

    submitted_at = Column(DateTime(timezone=True), server_default=func.now())