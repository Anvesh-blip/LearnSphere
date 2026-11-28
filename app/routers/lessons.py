from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.course import Course
from app.models.lesson import Lesson
from app.schemas.lesson import LessonCreate, LessonResponse

router = APIRouter(
    prefix="/courses",
    tags=["Lessons"]
)


@router.post("/{course_id}/lessons", response_model=LessonResponse)
def create_lesson(
    course_id: int,
    lesson_data: LessonCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Only instructors can create lessons
    if current_user.role != "instructor":
        raise HTTPException(
            status_code=403,
            detail="Only instructors can create lessons"
        )

    # Find the course
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    # Check course ownership
    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not the owner of this course"
        )

    # Create lesson
    new_lesson = Lesson(
        title=lesson_data.title,
        content=lesson_data.content,
        video_url=lesson_data.video_url,
        order=lesson_data.order,
        course_id=course_id
    )

    db.add(new_lesson)
    db.commit()
    db.refresh(new_lesson)

    return new_lesson

@router.get("/lessons/{lesson_id}", response_model=LessonResponse)
def get_lesson(
    lesson_id: int,
    db: Session = Depends(get_db)
):

    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id
    ).first()

    if not lesson:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found"
        )

    return lesson

@router.put("/lessons/{lesson_id}", response_model=LessonResponse)
def update_lesson(
    lesson_id: int,
    lesson_data: LessonCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Find the lesson
    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id
    ).first()

    if not lesson:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found"
        )

    # Find the course associated with the lesson
    course = db.query(Course).filter(
        Course.id == lesson.course_id
    ).first()

    # Check instructor ownership
    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not the owner of this course"
        )

    # Update lesson fields
    lesson.title = lesson_data.title
    lesson.content = lesson_data.content
    lesson.video_url = lesson_data.video_url
    lesson.order = lesson_data.order

    db.commit()
    db.refresh(lesson)

    return lesson

@router.delete("/lessons/{lesson_id}")
def delete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Find the lesson
    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id
    ).first()

    if not lesson:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found"
        )

    # Find the course associated with the lesson
    course = db.query(Course).filter(
        Course.id == lesson.course_id
    ).first()

    # Check instructor ownership
    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not the owner of this course"
        )

    # Delete lesson
    db.delete(lesson)
    db.commit()

    return {"message": "Lesson deleted successfully"}