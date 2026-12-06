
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


# CREATE QUIZ - INSTRUCTORS ONLY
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


# GET ALL QUIZZES - PUBLIC
@router.get("/", response_model=list[QuizResponse])
def get_quizzes(
    db: Session = Depends(get_db)
):

    quizzes = db.query(Quiz).filter(
    Quiz.is_published.is_(True)
    ).all()

    return quizzes


# GET QUIZ BY ID - PUBLIC
@router.get("/{quiz_id}", response_model=QuizResponse)
def get_quiz(
    quiz_id: int,
    db: Session = Depends(get_db)
):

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
            status_code=404,
            detail="Quiz not found"
    )

    return quiz


# ADD QUESTION - COURSE OWNER INSTRUCTOR ONLY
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


# GET QUIZ QUESTIONS - PUBLIC
@router.get(
    "/{quiz_id}/questions",
    response_model=list[QuestionResponse]
)
def get_quiz_questions(
    quiz_id: int,
    db: Session = Depends(get_db)
):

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
            status_code=404,
            detail="Quiz not found"
    )

    questions = db.query(Question).filter(
        Question.quiz_id == quiz_id
    ).all()

    return questions


# SUBMIT QUIZ - STUDENTS ONLY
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

    new_attempt = Attempt(
        student_id=current_user.id,
        quiz_id=quiz_id,
        score=score,
        total_questions=len(questions)
    )

    db.add(new_attempt)
    db.commit()
    db.refresh(new_attempt)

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

    return new_attempt


# GET STUDENT ATTEMPTS - OWN RECORDS ONLY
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


# GET SINGLE ATTEMPT - OWN RECORDS ONLY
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


# REVIEW ATTEMPT - OWN RECORDS ONLY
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

    answer_rows = db.query(
        AttemptAnswer,
        Question
    ).join(
        Question,
        AttemptAnswer.question_id == Question.id
    ).filter(
        AttemptAnswer.attempt_id == attempt_id
    ).all()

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
