
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.dependencies import require_role

from app.models.quiz import Quiz
from app.models.user import User
from app.models.course import Course
from app.models.question import Question
from app.models.attempt import Attempt
from app.models.attempt_answer import AttemptAnswer
from app.models.enrollment import Enrollment

from app.schemas.quiz import QuizCreate, QuizResponse
from app.schemas.question import QuestionCreate, QuestionResponse
from app.schemas.attempt import (
    QuizSubmission,
    AttemptResponse,
    AnswerReview,
    QuizReviewResponse
)

router = APIRouter(prefix="/quizzes", tags=["Quizzes"])


# ============================================================
# CREATE QUIZ - INSTRUCTORS ONLY
# ============================================================

@router.post("/", response_model=QuizResponse, status_code=201)
def create_quiz(
    quiz_data: QuizCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    course = db.query(Course).filter(
        Course.id == quiz_data.course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only create quizzes for your own courses"
        )

    new_quiz = Quiz(
        title=quiz_data.title,
        description=quiz_data.description,
        course_id=quiz_data.course_id,
        is_published=quiz_data.is_published
    )

    db.add(new_quiz)
    db.commit()
    db.refresh(new_quiz)

    return new_quiz


# ============================================================
# GET INSTRUCTOR'S QUIZZES
# ============================================================

@router.get(
    "/instructor/my-quizzes",
    response_model=list[QuizResponse]
)
def get_instructor_quizzes(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    quizzes = (
        db.query(Quiz)
        .join(Course, Quiz.course_id == Course.id)
        .filter(Course.instructor_id == current_user.id)
        .all()
    )

    return quizzes


# ============================================================
# PUBLISH QUIZ - COURSE OWNER INSTRUCTOR ONLY
# ============================================================

@router.patch("/{quiz_id}/publish", response_model=QuizResponse)
def publish_quiz(
    quiz_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    quiz = db.query(Quiz).filter(
        Quiz.id == quiz_id
    ).first()

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    course = db.query(Course).filter(
        Course.id == quiz.course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only publish quizzes for your own courses"
        )

    question_count = db.query(Question).filter(
        Question.quiz_id == quiz_id
    ).count()

    if question_count == 0:
        raise HTTPException(
            status_code=400,
            detail="Add at least one question before publishing the quiz"
        )

    quiz.is_published = True

    db.commit()
    db.refresh(quiz)

    return quiz


# ============================================================
# GET ALL PUBLIC QUIZZES
# Both quiz and course must be published
# ============================================================

@router.get("/", response_model=list[QuizResponse])
def get_quizzes(
    db: Session = Depends(get_db)
):
    quizzes = (
        db.query(Quiz)
        .join(Course, Quiz.course_id == Course.id)
        .filter(
            Quiz.is_published.is_(True),
            Course.is_published.is_(True)
        )
        .all()
    )

    return quizzes


# ============================================================
# GET QUIZ BY ID - PUBLIC
# Both quiz and course must be published
# ============================================================

@router.get("/{quiz_id}", response_model=QuizResponse)
def get_quiz(
    quiz_id: int,
    db: Session = Depends(get_db)
):
    quiz = (
        db.query(Quiz)
        .join(Course, Quiz.course_id == Course.id)
        .filter(
            Quiz.id == quiz_id,
            Quiz.is_published.is_(True),
            Course.is_published.is_(True)
        )
        .first()
    )

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    return quiz


# ============================================================
# GET INSTRUCTOR PERFORMANCE - INSTRUCTOR ONLY
# ============================================================

@router.get("/instructor/performance")
def get_instructor_performance(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    attempt_rows = (
        db.query(Attempt, Quiz, Course, User)
        .join(Quiz, Attempt.quiz_id == Quiz.id)
        .join(Course, Quiz.course_id == Course.id)
        .join(User, Attempt.student_id == User.id)
        .filter(Course.instructor_id == current_user.id)
        .order_by(Attempt.submitted_at.desc())
        .all()
    )

    total_attempts = len(attempt_rows)

    if total_attempts == 0:
        return {
            "total_attempts": 0,
            "average_score": 0,
            "highest_score": 0,
            "lowest_score": 0,
            "quiz_performance": [],
            "student_performance": []
        }

    percentages = []
    quiz_data = {}
    student_data = {}

    for attempt, quiz, course, student in attempt_rows:
        percentage = (
            (attempt.score / attempt.total_questions) * 100
            if attempt.total_questions > 0
            else 0
        )

        percentages.append(percentage)

        # Quiz-wise performance
        if quiz.id not in quiz_data:
            quiz_data[quiz.id] = {
                "quiz_id": quiz.id,
                "quiz_title": quiz.title,
                "course_title": course.title,
                "total_attempts": 0,
                "scores": []
            }

        quiz_data[quiz.id]["total_attempts"] += 1
        quiz_data[quiz.id]["scores"].append(percentage)

        # Student-wise performance
        if student.id not in student_data:
            student_data[student.id] = {
                "student_id": student.id,
                "student_name": student.full_name,
                "total_attempts": 0,
                "scores": []
            }

        student_data[student.id]["total_attempts"] += 1
        student_data[student.id]["scores"].append(percentage)

    # Format quiz-wise results
    quiz_performance = []

    for quiz in quiz_data.values():
        scores = quiz["scores"]

        quiz_performance.append({
            "quiz_id": quiz["quiz_id"],
            "quiz_title": quiz["quiz_title"],
            "course_title": quiz["course_title"],
            "total_attempts": quiz["total_attempts"],
            "average_score": round(sum(scores) / len(scores), 2),
            "highest_score": round(max(scores), 2),
            "lowest_score": round(min(scores), 2)
        })

    # Format student-wise results
    student_performance = []

    for student in student_data.values():
        scores = student["scores"]

        student_performance.append({
            "student_id": student["student_id"],
            "student_name": student["student_name"],
            "total_attempts": student["total_attempts"],
            "average_score": round(sum(scores) / len(scores), 2)
        })

    return {
        "total_attempts": total_attempts,
        "average_score": round(
            sum(percentages) / len(percentages), 2
        ),
        "highest_score": round(max(percentages), 2),
        "lowest_score": round(min(percentages), 2),
        "quiz_performance": quiz_performance,
        "student_performance": student_performance
    }


# ============================================================
# ADD QUESTION - COURSE OWNER INSTRUCTOR ONLY
# ============================================================

@router.post(
    "/{quiz_id}/questions",
    response_model=QuestionResponse,
    status_code=201
)
def add_question(
    quiz_id: int,
    question_data: QuestionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("instructor"))
):
    quiz = db.query(Quiz).filter(
        Quiz.id == quiz_id
    ).first()

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    course = db.query(Course).filter(
        Course.id == quiz.course_id
    ).first()

    if not course:
        raise HTTPException(
            status_code=404,
            detail="Course not found"
        )

    if course.instructor_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only add questions to your own course quizzes"
        )

    new_question = Question(
        question_text=question_data.question_text,
        option_a=question_data.option_a,
        option_b=question_data.option_b,
        option_c=question_data.option_c,
        option_d=question_data.option_d,
        correct_answer=question_data.correct_answer,
        quiz_id=quiz_id
    )

    db.add(new_question)
    db.commit()
    db.refresh(new_question)

    return new_question


# ============================================================
# GET QUIZ QUESTIONS - PUBLIC
# Both quiz and course must be published
# Correct answers are not exposed by QuestionResponse
# ============================================================

@router.get(
    "/{quiz_id}/questions",
    response_model=list[QuestionResponse]
)
def get_quiz_questions(
    quiz_id: int,
    db: Session = Depends(get_db)
):
    quiz = (
        db.query(Quiz)
        .join(Course, Quiz.course_id == Course.id)
        .filter(
            Quiz.id == quiz_id,
            Quiz.is_published.is_(True),
            Course.is_published.is_(True)
        )
        .first()
    )

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    questions = db.query(Question).filter(
        Question.quiz_id == quiz_id
    ).all()

    return questions


# ============================================================
# SUBMIT QUIZ - STUDENTS ONLY
# ============================================================

@router.post(
    "/{quiz_id}/submit/{student_id}",
    response_model=AttemptResponse,
    status_code=201
)
def submit_quiz(
    quiz_id: int,
    student_id: int,
    submission: QuizSubmission,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    # Prevent submitting on behalf of another student
    if student_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only submit quizzes for your own account"
        )

    quiz = db.query(Quiz).filter(
        Quiz.id == quiz_id
    ).first()

    if not quiz:
        raise HTTPException(
            status_code=404,
            detail="Quiz not found"
        )

    if not quiz.is_published:
        raise HTTPException(
            status_code=403,
            detail="This quiz is not published yet"
        )

    # Ensure the associated course is published
    course = db.query(Course).filter(
        Course.id == quiz.course_id
    ).first()

    if not course or not course.is_published:
        raise HTTPException(
            status_code=403,
            detail="This course is not published yet"
        )

    # Check course enrollment
    enrollment = db.query(Enrollment).filter(
        Enrollment.student_id == current_user.id,
        Enrollment.course_id == quiz.course_id
    ).first()

    if not enrollment:
        raise HTTPException(
            status_code=403,
            detail="You must enroll in this course before submitting the quiz"
        )

    questions = db.query(Question).filter(
        Question.quiz_id == quiz_id
    ).all()

    if not questions:
        raise HTTPException(
            status_code=400,
            detail="Quiz has no questions"
        )

    score = 0
    answer_records = []

    question_map = {q.id: q for q in questions}
    answered_question_ids = set()

    for answer in submission.answers:
        question = question_map.get(answer.question_id)

        if not question:
            raise HTTPException(
                status_code=400,
                detail="Question does not belong to this quiz"
            )

        if answer.question_id in answered_question_ids:
            raise HTTPException(
                status_code=400,
                detail="Duplicate answer for a question"
            )

        selected = answer.selected_answer.upper()

        if selected not in ["A", "B", "C", "D"]:
            raise HTTPException(
                status_code=400,
                detail="Selected answer must be A, B, C, or D"
            )

        answered_question_ids.add(answer.question_id)

        is_correct = selected == question.correct_answer

        if is_correct:
            score += 1

        answer_records.append({
            "question_id": question.id,
            "selected_answer": selected,
            "correct_answer": question.correct_answer,
            "is_correct": is_correct
        })

    # Create attempt and save all answers in one transaction
    new_attempt = Attempt(
        student_id=current_user.id,
        quiz_id=quiz_id,
        score=score,
        total_questions=len(questions)
    )

    db.add(new_attempt)
    db.flush()

    for record in answer_records:
        new_answer = AttemptAnswer(
            attempt_id=new_attempt.id,
            question_id=record["question_id"],
            selected_answer=record["selected_answer"],
            correct_answer=record["correct_answer"],
            is_correct=record["is_correct"]
        )

        db.add(new_answer)

    db.commit()
    db.refresh(new_attempt)

    return new_attempt


# ============================================================
# GET STUDENT ATTEMPTS - OWN RECORDS ONLY
# ============================================================

@router.get(
    "/attempts/student/{student_id}",
    response_model=list[AttemptResponse]
)
def get_student_attempts(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    if student_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only view your own attempts"
        )

    attempts = db.query(Attempt).filter(
        Attempt.student_id == current_user.id
    ).order_by(
        Attempt.submitted_at.desc()
    ).all()

    return attempts


# ============================================================
# GET SINGLE ATTEMPT - OWN RECORDS ONLY
# ============================================================

@router.get(
    "/attempts/{attempt_id}",
    response_model=AttemptResponse
)
def get_attempt(
    attempt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    attempt = db.query(Attempt).filter(
        Attempt.id == attempt_id,
        Attempt.student_id == current_user.id
    ).first()

    if not attempt:
        raise HTTPException(
            status_code=404,
            detail="Attempt not found"
        )

    return attempt


# ============================================================
# REVIEW ATTEMPT - OWN RECORDS ONLY
# ============================================================

@router.get(
    "/attempts/{attempt_id}/review",
    response_model=QuizReviewResponse
)
def review_quiz_attempt(
    attempt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student"))
):
    attempt = db.query(Attempt).filter(
        Attempt.id == attempt_id,
        Attempt.student_id == current_user.id
    ).first()

    if not attempt:
        raise HTTPException(
            status_code=404,
            detail="Attempt not found"
        )

    answer_rows = (
        db.query(AttemptAnswer, Question)
        .join(
            Question,
            AttemptAnswer.question_id == Question.id
        )
        .filter(AttemptAnswer.attempt_id == attempt_id)
        .all()
    )

    answer_reviews = []

    for answer_record, question in answer_rows:
        answer_reviews.append(
            AnswerReview(
                question_id=question.id,
                question_text=question.question_text,
                selected_answer=answer_record.selected_answer,
                correct_answer=answer_record.correct_answer,
                is_correct=answer_record.is_correct
            )
        )

    return QuizReviewResponse(
        attempt_id=attempt.id,
        quiz_id=attempt.quiz_id,
        student_id=attempt.student_id,
        score=attempt.score,
        total_questions=attempt.total_questions,
        answers=answer_reviews
    )
