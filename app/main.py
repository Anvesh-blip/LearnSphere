from fastapi import FastAPI
from app.routers import health, auth, users, courses
from app.db.database import engine, Base
from app.models.user import User
from app.models.course import Course
from app.models.lesson import Lesson
from app.routers import lessons
from app.models.enrollment import Enrollment
from app.routers import enrollments
from app.models.progress import Progress
from app.routers import progress
from app.models.quiz import Quiz
from app.models.question import Question
from app.routers import quizzes
from app.models.attempt import Attempt
from app.models.attempt_answer import AttemptAnswer

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="LearnSphere LMS",
    description="Learning Management System API",
    version="1.0.0"
)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(courses.router)
app.include_router(lessons.router)
app.include_router(enrollments.router)
app.include_router(progress.router)
app.include_router(quizzes.router)


@app.get("/")
def home():
    return {"message": "Welcome to LearnSphere LMS"}
