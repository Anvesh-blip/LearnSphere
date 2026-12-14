
from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.sql import func

from app.db.database import Base


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(200), nullable=False)

    # Text lesson content
    content = Column(Text, nullable=True)

    # Video lesson URL
    video_url = Column(String(500), nullable=True)

    # PDF learning material
    pdf_url = Column(String(1000), nullable=True)
    pdf_filename = Column(String(255), nullable=True)
    pdf_storage_name = Column(String(255), nullable=True)
    order = Column(Integer, nullable=False)

    course_id = Column(
        Integer,
        ForeignKey("courses.id"),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
