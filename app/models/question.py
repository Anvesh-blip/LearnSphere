from sqlalchemy import Column, Integer, String, Text, ForeignKey, CheckConstraint
from app.db.database import Base

class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint(
            "correct_answer IN ('A', 'B', 'C', 'D')",
            name="valid_correct_answer"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    question_text = Column(Text, nullable=False)

    option_a = Column(String(255), nullable=False)
    option_b = Column(String(255), nullable=False)
    option_c = Column(String(255), nullable=False)
    option_d = Column(String(255), nullable=False)

    correct_answer = Column(String(1), nullable=False)

    quiz_id = Column(Integer, ForeignKey("quizzes.id"), nullable=False)