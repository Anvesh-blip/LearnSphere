
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.database import get_db
from app.core.dependencies import require_role
from app.models.user import User
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.quiz import Quiz
from app.schemas.course import CourseCreate, CourseResponse, CourseUpdate


router = APIRouter(
    prefix="/courses",
    tags=["Courses"]
)


# CREATE COURSE - Instructor only
@router.post("/", response_model=CourseResponse, status_code=201)
def create_course(
    course_data: CourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    new_course = Course(
        title=course_data.title,
        description=course_data.description,
        price=course_data.price,
        instructor_id=current_user.id
    )

    db.add(new_course)
    db.commit()
    db.refresh(new_course)

    return new_course


# GET ALL PUBLISHED COURSES - Public
@router.get("/", response_model=list[CourseResponse])
def get_all_courses(
    db: Session = Depends(get_db)
):
    courses = db.query(Course).filter(
        Course.is_published == True
    ).all()

    return courses


# GET INSTRUCTOR'S OWN COURSES
@router.get(
    "/instructor/my-courses",
    response_model=list[CourseResponse]
)
def get_instructor_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    courses = db.query(Course).filter(
        Course.instructor_id == current_user.id
    ).all()

    return courses


# INSTRUCTOR DASHBOARD STATISTICS
@router.get("/instructor/dashboard")
def get_instructor_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    courses = db.query(Course).filter(
        Course.instructor_id == current_user.id
    ).all()

    course_ids = [course.id for course in courses]

    total_courses = len(courses)

    published_courses = sum(
        1 for course in courses if course.is_published
    )

    total_enrollments = 0
    unique_students = 0
    total_quizzes = 0
    published_quizzes = 0

    if course_ids:

        total_enrollments = db.query(Enrollment).filter(
            Enrollment.course_id.in_(course_ids)
        ).count()

        unique_students = db.query(
            func.count(func.distinct(Enrollment.student_id))
        ).filter(
            Enrollment.course_id.in_(course_ids)
        ).scalar() or 0

        total_quizzes = db.query(Quiz).filter(
            Quiz.course_id.in_(course_ids)
        ).count()

        published_quizzes = db.query(Quiz).filter(
            Quiz.course_id.in_(course_ids),
            Quiz.is_published == True
        ).count()

    return {
        "total_courses": total_courses,
        "published_courses": published_courses,
        "total_enrollments": total_enrollments,
        "unique_students": unique_students,
        "total_quizzes": total_quizzes,
        "published_quizzes": published_quizzes
    }


# GET COURSE BY ID
@router.get("/{course_id}", response_model=CourseResponse)
def get_course_by_id(
    course_id: int,
    db: Session = Depends(get_db)
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    return course


# UPDATE COURSE - Instructor can update own course
@router.put("/{course_id}", response_model=CourseResponse)
def update_course(
    course_id: int,
    course_data: CourseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own courses"
        )

    course.title = course_data.title
    course.description = course_data.description
    course.price = course_data.price

    db.commit()
    db.refresh(course)

    return course


# PUBLISH COURSE - Instructor can publish own course
@router.post("/{course_id}/publish", response_model=CourseResponse)
def publish_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only publish your own courses"
        )

    course.is_published = True

    db.commit()
    db.refresh(course)

    return course


# DELETE COURSE - Instructor can delete own course
@router.delete("/{course_id}")
def delete_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only delete your own courses"
        )

    db.delete(course)
    db.commit()

    return {
        "message": "Course deleted successfully"
    }
