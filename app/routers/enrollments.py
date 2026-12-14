
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.db.database import get_db
from app.core.dependencies import require_role
from app.models.user import User
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.schemas.enrollment import EnrollmentCreate, EnrollmentResponse


router = APIRouter(
    prefix="/enrollments",
    tags=["Enrollments"]
)


# ENROLL IN COURSE - Student only
@router.post("/", response_model=EnrollmentResponse, status_code=201)
def enroll_in_course(
    enrollment_data: EnrollmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    course = db.query(Course).filter(
        Course.id == enrollment_data.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    existing_enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == enrollment_data.course_id
    ).first()

    if existing_enrollment:
        raise HTTPException(
            status_code=409,
            detail="You are already enrolled in this course"
        )

    new_enrollment = Enrollment(
        student_id=current_user.id,
        course_id=enrollment_data.course_id
    )

    db.add(new_enrollment)
    db.commit()
    db.refresh(new_enrollment)

    return new_enrollment


# GET MY ENROLLMENTS - Student only
@router.get("/my-courses", response_model=list[EnrollmentResponse])
def get_my_enrollments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    enrollments = (
        db.query(Enrollment)
        .options(joinedload(Enrollment.course))
        .filter(Enrollment.student_id == current_user.id)
        .all()
    )

    return enrollments


# GET STUDENTS ENROLLED IN INSTRUCTOR'S COURSES - Instructor only
@router.get("/instructor/students")
def get_instructor_students(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    enrollments = (
        db.query(Enrollment, User, Course)
        .join(User, Enrollment.student_id == User.id)
        .join(Course, Enrollment.course_id == Course.id)
        .filter(Course.instructor_id == current_user.id)
        .all()
    )

    students = []

    for enrollment, student, course in enrollments:
        students.append({
            "enrollment_id": enrollment.id,
            "student_id": student.id,
            "student_name": student.full_name,
            "student_email": student.email,
            "course_id": course.id,
            "course_title": course.title
        })

    return students



# GET SINGLE ENROLLMENT - Student only
@router.get("/{enrollment_id}", response_model=EnrollmentResponse)
def get_enrollment(
    enrollment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    enrollment = (
        db.query(Enrollment)
        .options(joinedload(Enrollment.course))
        .filter(
            Enrollment.id == enrollment_id,
            Enrollment.student_id == current_user.id
        )
        .first()
    )

    if enrollment is None:
        raise HTTPException(
            status_code=404,
            detail="Enrollment not found"
        )

    return enrollment


# CANCEL ENROLLMENT - Student only
@router.delete("/{enrollment_id}")
def cancel_enrollment(
    enrollment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    enrollment = db.query(Enrollment).filter(
        Enrollment.id == enrollment_id,
        Enrollment.student_id == current_user.id
    ).first()

    if enrollment is None:
        raise HTTPException(
            status_code=404,
            detail="Enrollment not found"
        )

    db.delete(enrollment)
    db.commit()

    return {
        "message": "Enrollment cancelled successfully"
    }
