from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.lesson import Lesson
from app.models.course import Course
from app.models.progress import Progress
from app.schemas.progress import ProgressResponse
from app.models.enrollment import Enrollment
from app.schemas.progress import ProgressResponse, CourseProgressResponse

router = APIRouter(
    prefix="/progress",
    tags=["Progress"]
)

@router.post("/{lesson_id}/complete", response_model=ProgressResponse, status_code=201)
def complete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only students can complete lessons
    if current_user.role != "student":
        raise HTTPException(
            status_code=403,
            detail="Only students can complete lessons"
        )

    # Check whether the lesson exists
    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id
    ).first()

    if not lesson:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found"
        )

    # Check whether the student is enrolled in the course
    enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == lesson.course_id
    ).first()

    if not enrollment:
        raise HTTPException(
            status_code=403,
            detail="You are not enrolled in this course"
        )

    # Check whether progress already exists
    existing_progress = db.query(Progress).filter(
        Progress.student_id == current_user.id,
        Progress.lesson_id == lesson_id
    ).first()

    if existing_progress:
        raise HTTPException(
            status_code=409,
            detail="Lesson is already completed"
        )

    # Create progress record
    new_progress = Progress(
        student_id=current_user.id,
        lesson_id=lesson_id,
        is_completed=True,
        completed_at=datetime.now(timezone.utc)
    )

    db.add(new_progress)
    db.commit()
    db.refresh(new_progress)

    return new_progress

@router.get("/my-progress", response_model=list[ProgressResponse])
def get_my_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "student":
        raise HTTPException(
            status_code=403,
            detail="Only students can view their progress"
        )

    progress_records = db.query(Progress).filter(
        Progress.student_id == current_user.id
    ).all()

    return progress_records

@router.get("/course/{course_id}", response_model=CourseProgressResponse)
def get_course_progress(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "student":
        raise HTTPException(
            status_code=403,
            detail="Only students can view course progress"
        )

    # Check whether the course exists
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    # Check whether the student is enrolled
    enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == course_id
    ).first()

    if not enrollment:
        raise HTTPException(
            status_code=403,
            detail="You are not enrolled in this course"
        )

    # Count total lessons
    total_lessons = db.query(Lesson).filter(
        Lesson.course_id == course_id
    ).count()

    # Count completed lessons belonging to this course
    completed_lessons = db.query(Progress).join(
        Lesson, Progress.lesson_id == Lesson.id
    ).filter(
        Progress.student_id == current_user.id,
        Lesson.course_id == course_id,
        Progress.is_completed == True
    ).count()

    # Calculate percentage
    if total_lessons == 0:
        completion_percentage = 0.0
    else:
        completion_percentage = round(
            (completed_lessons / total_lessons) * 100, 2
        )

    return {
        "course_id": course_id,
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons,
        "completion_percentage": completion_percentage
    }

