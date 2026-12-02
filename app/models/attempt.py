from sqlalchemy import Column, Integer, DateTime, ForeignKey
from sqlalchemy.sql import func

from app.db.database import Base


class Attempt(Base):
    __tablename__ = "attempts"

    id = Column(Integer, primary_key=True, index=True)

    student_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)

    score = Column(Integer, nullable=False)

    total_questions = Column(Integer, nullable=False)

    submitted_at = Column(DateTime(timezone=True), server_default=func.now())