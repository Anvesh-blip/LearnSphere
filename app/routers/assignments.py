
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File
)
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.dependencies import require_role

from app.models.user import User
from app.models.course import Course
from app.models.assignment import Assignment
from app.models.enrollment import Enrollment
from app.models.assignment_submission import AssignmentSubmission
from fastapi.responses import FileResponse

from app.schemas.assignment import (
    AssignmentCreate,
    AssignmentResponse
)
from app.schemas.assignment_submission import (
    AssignmentSubmissionResponse,
    InstructorAssignmentSubmissionResponse,
    AssignmentReview,
    StudentAssignmentSubmissionResponse
)

router = APIRouter(
    prefix="/courses",
    tags=["Assignments"]
)

# Upload configuration
UPLOAD_DIR = Path("uploads/assignments")
MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".txt",
    ".zip"
}


# CREATE ASSIGNMENT - INSTRUCTOR
@router.post(
    "/{course_id}/assignments",
    response_model=AssignmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_assignment(
    course_id: int,
    assignment_data: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(404, "Course not found")

    if course.instructor_id != current_user.id:
        raise HTTPException(
            403,
            "You can only create assignments for your own courses"
        )

    if assignment_data.due_date <= datetime.now(timezone.utc):
        raise HTTPException(
            400,
            "Assignment due date must be in the future"
        )

    new_assignment = Assignment(
        title=assignment_data.title,
        description=assignment_data.description,
        due_date=assignment_data.due_date,
        max_marks=assignment_data.max_marks,
        course_id=course_id
    )

    db.add(new_assignment)
    db.commit()
    db.refresh(new_assignment)

    return new_assignment


# GET ASSIGNMENTS - INSTRUCTOR AND ENROLLED STUDENT
@router.get(
    "/{course_id}/assignments",
    response_model=list[AssignmentResponse]
)
def get_course_assignments(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("instructor", "student")
    )
):
    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(404, "Course not found")

    if current_user.role == "instructor":
        if course.instructor_id != current_user.id:
            raise HTTPException(
                403,
                "You can only view assignments for your own courses"
            )

    elif current_user.role == "student":
        if not course.is_published:
            raise HTTPException(
                403,
                "This course is not published"
            )

        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == course_id
        ).first()

        if enrollment is None:
            raise HTTPException(
                403,
                "You must enroll in this course to view assignments"
            )

    return db.query(Assignment).filter(
        Assignment.course_id == course_id
    ).order_by(
        Assignment.due_date.asc()
    ).all()


# STUDENT SUBMITS ASSIGNMENT FILE
@router.post(
    "/assignments/{assignment_id}/submit",
    response_model=AssignmentSubmissionResponse,
    status_code=status.HTTP_201_CREATED
)
async def submit_assignment(
    assignment_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    assignment = db.query(Assignment).filter(
        Assignment.id == assignment_id
    ).first()

    if assignment is None:
        raise HTTPException(404, "Assignment not found")

    course = db.query(Course).filter(
        Course.id == assignment.course_id
    ).first()

    if course is None or not course.is_published:
        raise HTTPException(
            403,
            "This course is not available"
        )

    enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == assignment.course_id
    ).first()

    if enrollment is None:
        raise HTTPException(
            403,
            "You must enroll in this course to submit assignments"
        )

    due_date = assignment.due_date

    if due_date.tzinfo is None:
        due_date = due_date.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) > due_date:
        raise HTTPException(
            400,
            "Assignment submission deadline has passed"
        )

    if not file.filename:
        raise HTTPException(400, "Filename is required")

    safe_filename = file.filename.replace("\\", "/").split("/")[-1]
    extension = Path(safe_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            400,
            "Allowed file types: PDF, DOC, DOCX, TXT and ZIP"
        )

    file_content = await file.read(MAX_FILE_SIZE + 1)

    if not file_content:
        raise HTTPException(400, "Uploaded file is empty")

    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            413,
            "File size cannot exceed 10 MB"
        )

    # Basic file-content validation
    if extension == ".pdf" and not file_content.startswith(b"%PDF-"):
        raise HTTPException(400, "Invalid PDF file")

    if extension in {".docx", ".zip"} and not file_content.startswith(b"PK"):
        raise HTTPException(400, "Invalid ZIP/DOCX file")

    if extension == ".doc" and not file_content.startswith(
        bytes.fromhex("D0CF11E0A1B11AE1")
    ):
        raise HTTPException(400, "Invalid DOC file")

    if extension == ".txt" and b"\x00" in file_content:
        raise HTTPException(400, "Invalid TXT file")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    storage_name = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / storage_name

    existing_submission = db.query(AssignmentSubmission).filter(
        AssignmentSubmission.assignment_id == assignment_id,
        AssignmentSubmission.student_id == current_user.id
    ).first()

    old_storage_name = (
        existing_submission.storage_name
        if existing_submission
        else None
    )

    try:
        file_path.write_bytes(file_content)

        if existing_submission:
            existing_submission.file_name = safe_filename
            existing_submission.storage_name = storage_name
            existing_submission.submitted_at = datetime.now(timezone.utc)

            # A new submission needs a new review.
            existing_submission.marks_obtained = None
            existing_submission.feedback = None
            existing_submission.reviewed_at = None

            submission = existing_submission

        else:
            submission = AssignmentSubmission(
                assignment_id=assignment_id,
                student_id=current_user.id,
                file_name=safe_filename,
                storage_name=storage_name
            )

            db.add(submission)

        db.commit()
        db.refresh(submission)

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise

    # Remove the previous file only after the database update succeeds.
    if old_storage_name and old_storage_name != storage_name:
        old_path = UPLOAD_DIR / old_storage_name

        if old_path.exists():
            old_path.unlink()

    return submission


# DOWNLOAD ASSIGNMENT SUBMISSION
@router.get(
    "/assignments/submissions/{submission_id}/download"
)
def download_assignment_submission(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_role("student", "instructor")
    )
):
    submission = db.query(AssignmentSubmission).filter(
        AssignmentSubmission.id == submission_id
    ).first()

    if submission is None:
        raise HTTPException(
            status_code=404,
            detail="Assignment submission not found"
        )

    assignment = db.query(Assignment).filter(
        Assignment.id == submission.assignment_id
    ).first()

    if assignment is None:
        raise HTTPException(
            status_code=404,
            detail="Assignment not found"
        )

    course = db.query(Course).filter(
        Course.id == assignment.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    # STUDENT ACCESS
    if current_user.role == "student":

        if submission.student_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can only download your own submissions"
            )

        if not course.is_published:
            raise HTTPException(
                status_code=403,
                detail="This course is not published"
            )

        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == course.id
        ).first()

        if enrollment is None:
            raise HTTPException(
                status_code=403,
                detail="You are not enrolled in this course"
            )

    # INSTRUCTOR ACCESS
    elif current_user.role == "instructor":

        if course.instructor_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can only download submissions for your own courses"
            )

    # Validate stored filename
    storage_name = submission.storage_name

    if Path(storage_name).name != storage_name:
        raise HTTPException(
            status_code=400,
            detail="Invalid stored filename"
        )

    extension = Path(storage_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Invalid stored file type"
        )

    file_path = UPLOAD_DIR / storage_name

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Submitted file not found"
        )

    return FileResponse(
        path=str(file_path),
        filename=submission.file_name,
        media_type="application/octet-stream"
    )


# GET ASSIGNMENT SUBMISSIONS - INSTRUCTOR
@router.get(
    "/assignments/{assignment_id}/submissions",
    response_model=list[InstructorAssignmentSubmissionResponse]
)
def get_assignment_submissions(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    assignment = db.query(Assignment).filter(
        Assignment.id == assignment_id
    ).first()

    if assignment is None:
        raise HTTPException(
            status_code=404,
            detail="Assignment not found"
        )

    course = db.query(Course).filter(
        Course.id == assignment.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only view submissions for your own courses"
        )

    results = db.query(
        AssignmentSubmission,
        User
    ).join(
        User,
        AssignmentSubmission.student_id == User.id
    ).filter(
        AssignmentSubmission.assignment_id == assignment_id
    ).order_by(
        AssignmentSubmission.submitted_at.desc()
    ).all()

    return [
        {
            "id": submission.id,
            "assignment_id": submission.assignment_id,
            "student_id": submission.student_id,
            "student_name": student.full_name,
            "student_email": student.email,
            "file_name": submission.file_name,
            "submitted_at": submission.submitted_at,
            "marks_obtained": submission.marks_obtained,
            "feedback": submission.feedback,
            "reviewed_at": submission.reviewed_at
        }
        for submission, student in results
    ]
# REVIEW ASSIGNMENT SUBMISSION - INSTRUCTOR
@router.put(
    "/assignments/submissions/{submission_id}/review",
    response_model=AssignmentSubmissionResponse
)
def review_assignment_submission(
    submission_id: int,
    review: AssignmentReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    submission = db.query(AssignmentSubmission).filter(
        AssignmentSubmission.id == submission_id
    ).first()

    if submission is None:
        raise HTTPException(
            status_code=404,
            detail="Submission not found"
        )

    assignment = db.query(Assignment).filter(
        Assignment.id == submission.assignment_id
    ).first()

    if assignment is None:
        raise HTTPException(
            status_code=404,
            detail="Assignment not found"
        )

    course = db.query(Course).filter(
        Course.id == assignment.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only review submissions for your own courses"
        )

    if review.marks_obtained > assignment.max_marks:
        raise HTTPException(
            status_code=422,
            detail=f"Marks cannot exceed {assignment.max_marks}"
        )

    submission.marks_obtained = review.marks_obtained
    submission.feedback = review.feedback
    submission.reviewed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(submission)

    return submission

# GET MY ASSIGNMENT SUBMISSION - STUDENT
@router.get(
    "/assignments/{assignment_id}/my-submission",
    response_model=StudentAssignmentSubmissionResponse
)
def get_my_assignment_submission(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    assignment = db.query(Assignment).filter(
        Assignment.id == assignment_id
    ).first()

    if assignment is None:
        raise HTTPException(
            status_code=404,
            detail="Assignment not found"
        )

    enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == assignment.course_id
    ).first()

    if enrollment is None:
        raise HTTPException(
            status_code=403,
            detail="You must enroll in this course to view submissions"
        )

    submission = db.query(AssignmentSubmission).filter(
        AssignmentSubmission.assignment_id == assignment_id,
        AssignmentSubmission.student_id == current_user.id
    ).first()

    if submission is None:
        raise HTTPException(
            status_code=404,
            detail="You have not submitted this assignment"
        )

    return submission