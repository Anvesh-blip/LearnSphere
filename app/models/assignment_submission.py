
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.db.database import Base


class AssignmentSubmission(Base):
    __tablename__ = "assignment_submissions"

    __table_args__ = (
        UniqueConstraint(
            "assignment_id",
            "student_id",
            name="unique_assignment_student"
        ),
        CheckConstraint(
            "marks_obtained IS NULL OR marks_obtained >= 0",
            name="check_submission_marks_nonnegative"
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    assignment_id = Column(
        Integer,
        ForeignKey("assignments.id"),
        nullable=False,
        index=True
    )

    student_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    file_name = Column(
        String(255),
        nullable=False
    )

    storage_name = Column(
        String(255),
        nullable=False
    )

    submitted_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    marks_obtained = Column(
        Float,
        nullable=True
    )

    feedback = Column(
        Text,
        nullable=True
    )

    reviewed_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    assignment = relationship("Assignment")

    student = relationship("User")
