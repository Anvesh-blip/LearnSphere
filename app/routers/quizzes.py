from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.quiz import Quiz
from app.models.user import User
from app.models.course import Course
from app.models.question import Question
from app.schemas.quiz import QuizCreate, QuizResponse
from app.schemas.question import QuestionCreate, QuestionResponse
from app.models.attempt import Attempt
from app.schemas.attempt import QuizSubmission, AttemptResponse

router = APIRouter(prefix="/quizzes", tags=["Quizzes"])


@router.post("/", response_model=QuizResponse, status_code=201)
def create_quiz(quiz_data: QuizCreate, db: Session = Depends(get_db)):

    # Check whether the course exists
    course = db.query(Course).filter(
        Course.id == quiz_data.course_id
    ).first()

    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Create quiz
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

@router.get("/", response_model=list[QuizResponse])
def get_quizzes(db: Session = Depends(get_db)):

    quizzes = db.query(Quiz).all()

    return quizzes

@router.get("/{quiz_id}", response_model=QuizResponse)
def get_quiz(quiz_id: int, db: Session = Depends(get_db)):

    quiz = db.query(Quiz).filter(
        Quiz.id == quiz_id
    ).first()

    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    return quiz

@router.post("/{quiz_id}/questions", response_model=QuestionResponse, status_code=201)
def add_question(quiz_id: int, question_data: QuestionCreate, db: Session = Depends(get_db)):

    # Check if quiz exists
    quiz = db.query(Quiz).filter(
        Quiz.id == quiz_id
    ).first()

    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    # Create question
    new_question = Question(
        question_text=question_data.question_text,
        option_a=question_data.option_a,
        option_b=question_data.option_b,
        option_c=question_data.option_c,
        option_d=question_data.option_d,
        correct_answer=question_data.correct_answer,
        quiz_id=quiz_id
    )

    # Save to database
    db.add(new_question)
    db.commit()
    db.refresh(new_question)

    return new_question

@router.get("/{quiz_id}/questions", response_model=list[QuestionResponse])
def get_quiz_questions(quiz_id: int, db: Session = Depends(get_db)):

    # Check whether quiz exists
    quiz = db.query(Quiz).filter(
        Quiz.id == quiz_id
    ).first()

    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    # Get questions belonging to this quiz
    questions = db.query(Question).filter(
        Question.quiz_id == quiz_id
    ).all()

    return questions

@router.post("/{quiz_id}/submit/{student_id}", response_model=AttemptResponse, status_code=201)
def submit_quiz(
    quiz_id: int,
    student_id: int,
    submission: QuizSubmission,
    db: Session = Depends(get_db)
):

    # Check quiz exists
    quiz = db.query(Quiz).filter(
        Quiz.id == quiz_id
    ).first()

    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found")

    # Check student exists
    student = db.query(User).filter(
        User.id == student_id
    ).first()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Get quiz questions
    questions = db.query(Question).filter(
        Question.quiz_id == quiz_id
    ).all()

    if not questions:
        raise HTTPException(status_code=400, detail="Quiz has no questions")

    # Calculate score
    score = 0

    for answer in submission.answers:
        question = next(
            (q for q in questions if q.id == answer.question_id),
            None
        )

        if question and question.correct_answer == answer.selected_answer.upper():
            score += 1

    # Save attempt
    new_attempt = Attempt(
        student_id=student_id,
        quiz_id=quiz_id,
        score=score,
        total_questions=len(questions)
    )

    db.add(new_attempt)
    db.commit()
    db.refresh(new_attempt)

    return new_attempt

@router.get("/attempts/student/{student_id}", response_model=list[AttemptResponse])
def get_student_attempts(
    student_id: int,
    db: Session = Depends(get_db)
):

    # Check whether student exists
    student = db.query(User).filter(
        User.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    # Get all attempts by this student
    attempts = db.query(Attempt).filter(
        Attempt.student_id == student_id
    ).order_by(Attempt.submitted_at.desc()).all()

    return attempts

@router.get("/attempts/{attempt_id}", response_model=AttemptResponse)
def get_attempt(
    attempt_id: int,
    db: Session = Depends(get_db)
):

    attempt = db.query(Attempt).filter(
        Attempt.id == attempt_id
    ).first()

    if not attempt:
        raise HTTPException(
            status_code=404,
            detail="Attempt not found"
        )

    return attempt