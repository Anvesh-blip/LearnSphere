
import re
import uuid
from pathlib import Path
from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
)
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_role
from app.core.storage import (
    get_storage_backend,
    upload_file,
    download_file,
    delete_file,
)
from app.db.database import get_db
from app.models.user import User
from app.models.course import Course
from app.models.lesson import Lesson
from app.models.enrollment import Enrollment
from app.schemas.lesson import LessonCreate, LessonResponse


router = APIRouter(
    prefix="/courses",
    tags=["Lessons"]
)


# --------------------------------------------------
# PDF STORAGE CONFIGURATION
# --------------------------------------------------

UPLOAD_DIR = Path("uploads/lessons")
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def get_pdf_path(storage_name: str):
    """
    Validate the generated PDF storage filename
    and return its local file path.
    """

    if not storage_name:
        return None

    if not re.fullmatch(r"[0-9a-f]{32}\.pdf", storage_name):
        return None

    return UPLOAD_DIR / storage_name


def get_pdf_storage_path(storage_name: str) -> str:
    """Return the object path used in Supabase Storage."""
    return f"lessons/{storage_name}"


# --------------------------------------------------
# COURSE ACCESS VALIDATION
# --------------------------------------------------

def check_course_access(
    course: Course,
    current_user: User,
    db: Session
):
    """
    Verify that the current user is allowed
    to access the course.
    """

    if current_user.role == "instructor":

        if course.instructor_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You are not the owner of this course"
            )

    elif current_user.role == "student":

        if not course.is_published:
            raise HTTPException(
                status_code=403,
                detail="Course not published"
            )

        enrollment = db.query(Enrollment).filter(
            Enrollment.student_id == current_user.id,
            Enrollment.course_id == course.id
        ).first()

        if enrollment is None:
            raise HTTPException(
                status_code=403,
                detail="You are not enrolled"
            )

    else:
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )


# --------------------------------------------------
# CREATE LESSON - INSTRUCTOR ONLY
# --------------------------------------------------

@router.post(
    "/{course_id}/lessons",
    response_model=LessonResponse
)
def create_lesson(
    course_id: int,
    lesson_data: LessonCreate,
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
            detail="You are not the owner of this course"
        )

    new_lesson = Lesson(
        title=lesson_data.title,
        content=lesson_data.content,
        video_url=lesson_data.video_url,
        pdf_url=None,
        pdf_filename=None,
        pdf_storage_name=None,
        order=lesson_data.order,
        course_id=course_id
    )

    db.add(new_lesson)
    db.commit()
    db.refresh(new_lesson)

    return new_lesson


# --------------------------------------------------
# UPLOAD PDF - COURSE OWNER ONLY
# --------------------------------------------------

@router.post(
    "/{course_id}/lessons/{lesson_id}/upload-pdf",
    response_model=LessonResponse
)
async def upload_lesson_pdf(
    course_id: int,
    lesson_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):

    try:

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
                detail="You are not the owner of this course"
            )

        lesson = db.query(Lesson).filter(
            Lesson.id == lesson_id,
            Lesson.course_id == course_id
        ).first()

        if lesson is None:
            raise HTTPException(
                status_code=404,
                detail="Lesson not found"
            )

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Filename is required"
            )

        original_filename = Path(
            file.filename.replace("\\", "/")
        ).name

        if Path(original_filename).suffix.lower() != ".pdf":
            raise HTTPException(
                status_code=400,
                detail="Only PDF files are allowed"
            )

        # Read at most 10 MB + 1 byte.
        file_content = await file.read(MAX_FILE_SIZE + 1)

        if len(file_content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="PDF file must not exceed 10 MB"
            )

        # Validate PDF signature.
        if not file_content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file"
            )

        # Generate a unique storage filename.
        safe_filename = f"{uuid.uuid4().hex}.pdf"
        file_path = UPLOAD_DIR / safe_filename

        backend = get_storage_backend()
        storage_path = get_pdf_storage_path(safe_filename)

        # Remember the previous PDF filename.
        old_storage_name = lesson.pdf_storage_name

        try:

            # Save the new PDF to the configured storage backend.
            if backend == "supabase":

                upload_file(
                    storage_path,
                    file_content,
                    "application/pdf"
                )

            else:

                file_path.write_bytes(file_content)

            # Update database metadata.
            lesson.pdf_url = (
                f"/courses/lessons/{lesson.id}/pdf"
            )

            lesson.pdf_filename = original_filename
            lesson.pdf_storage_name = safe_filename

            db.commit()

        except Exception:

            db.rollback()

            # Remove the newly uploaded file if saving failed.
            try:

                if backend == "supabase":

                    delete_file(storage_path)

                elif file_path.is_file():

                    file_path.unlink()

            except Exception:
                pass

            raise HTTPException(
                status_code=500,
                detail="Could not save PDF"
            )

        # Delete the previous PDF only after successful commit.
        if old_storage_name and old_storage_name != safe_filename:

            try:

                if backend == "supabase":

                    if get_pdf_path(old_storage_name) is not None:
                        delete_file(
                            get_pdf_storage_path(old_storage_name)
                        )

                else:

                    old_path = get_pdf_path(old_storage_name)

                    if old_path and old_path.is_file():
                        old_path.unlink()

            except Exception:
                pass

        db.refresh(lesson)

        return lesson

    finally:
        await file.close()


# --------------------------------------------------
# VIEW / DOWNLOAD PDF
# --------------------------------------------------

@router.get("/lessons/{lesson_id}/pdf")
def get_lesson_pdf(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id
    ).first()

    if lesson is None:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found"
        )

    course = db.query(Course).filter(
        Course.id == lesson.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    # Verify instructor ownership or student enrollment.
    check_course_access(
        course,
        current_user,
        db
    )

    if not lesson.pdf_url or not lesson.pdf_storage_name:
        raise HTTPException(
            status_code=404,
            detail="No PDF available"
        )

    # Validate generated storage filename.
    if get_pdf_path(lesson.pdf_storage_name) is None:
        raise HTTPException(
            status_code=404,
            detail="PDF not found"
        )

    backend = get_storage_backend()

    # Supabase Storage download.
    if backend == "supabase":

        try:

            file_content = download_file(
                get_pdf_storage_path(lesson.pdf_storage_name)
            )

        except Exception:

            raise HTTPException(
                status_code=404,
                detail="PDF file not found"
            )

        filename = lesson.pdf_filename or "lesson-material.pdf"

        return Response(
            content=file_content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f"inline; filename*=UTF-8''{quote(filename)}"
                )
            }
        )

    # Local storage download.
    file_path = get_pdf_path(lesson.pdf_storage_name)

    if file_path is None or not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="PDF file not found"
        )

    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=lesson.pdf_filename or "lesson-material.pdf",
        content_disposition_type="inline"
    )


# --------------------------------------------------
# GET ALL LESSONS FOR A COURSE
# --------------------------------------------------

@router.get(
    "/{course_id}/lessons",
    response_model=list[LessonResponse]
)
def get_course_lessons(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    course = db.query(Course).filter(
        Course.id == course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    check_course_access(
        course,
        current_user,
        db
    )

    return db.query(Lesson).filter(
        Lesson.course_id == course_id
    ).order_by(
        Lesson.order.asc(),
        Lesson.id.asc()
    ).all()


# --------------------------------------------------
# GET INDIVIDUAL LESSON - AUTHORIZED USERS ONLY
# --------------------------------------------------

@router.get(
    "/lessons/{lesson_id}",
    response_model=LessonResponse
)
def get_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id
    ).first()

    if lesson is None:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found"
        )

    course = db.query(Course).filter(
        Course.id == lesson.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    check_course_access(
        course,
        current_user,
        db
    )

    return lesson


# --------------------------------------------------
# UPDATE LESSON - INSTRUCTOR AND OWNER ONLY
# --------------------------------------------------

@router.put(
    "/lessons/{lesson_id}",
    response_model=LessonResponse
)
def update_lesson(
    lesson_id: int,
    lesson_data: LessonCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):

    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id
    ).first()

    if lesson is None:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found"
        )

    course = db.query(Course).filter(
        Course.id == lesson.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not the owner of this course"
        )

    # Update lesson content only.
    # PDF metadata is managed by the upload endpoint.
    lesson.title = lesson_data.title
    lesson.content = lesson_data.content
    lesson.video_url = lesson_data.video_url
    lesson.order = lesson_data.order

    db.commit()
    db.refresh(lesson)

    return lesson


# --------------------------------------------------
# DELETE LESSON - INSTRUCTOR AND OWNER ONLY
# --------------------------------------------------

@router.delete("/lessons/{lesson_id}")
def delete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):

    lesson = db.query(Lesson).filter(
        Lesson.id == lesson_id
    ).first()

    if lesson is None:
        raise HTTPException(
            status_code=404,
            detail="Lesson not found"
        )

    course = db.query(Course).filter(
        Course.id == lesson.course_id
    ).first()

    if course is None:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not the owner of this course"
        )

    # Save storage filename before deleting the lesson.
    storage_name = lesson.pdf_storage_name

    db.delete(lesson)
    db.commit()

    # Delete PDF only after successful database deletion.
    if storage_name and get_pdf_path(storage_name) is not None:

        try:

            backend = get_storage_backend()

            if backend == "supabase":

                delete_file(
                    get_pdf_storage_path(storage_name)
                )

            else:

                old_path = get_pdf_path(storage_name)

                if old_path and old_path.is_file():
                    old_path.unlink()

        except Exception:
            pass

    return {
        "message": "Lesson deleted successfully"
    }
