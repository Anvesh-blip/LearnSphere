
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import engine, Base

# Models
from app.models.user import User
from app.models.course import Course
from app.models.lesson import Lesson
from app.models.enrollment import Enrollment
from app.models.progress import Progress
from app.models.quiz import Quiz
from app.models.question import Question
from app.models.attempt import Attempt
from app.models.attempt_answer import AttemptAnswer
from app.models.assignment import Assignment
from app.models.assignment_submission import AssignmentSubmission

# Routers
from app.routers import (
    health,
    auth,
    users,
    courses,
    lessons,
    enrollments,
    progress,
    quizzes,
    assignments,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="LearnSphere LMS",
    description="Learning Management System API",
    version="1.0.0",
)

# CORS configuration
cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173"
)

allowed_origins = [
    origin.strip().rstrip("/")
    for origin in cors_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(courses.router)
app.include_router(lessons.router)
app.include_router(enrollments.router)
app.include_router(progress.router)
app.include_router(quizzes.router)
app.include_router(assignments.router)


@app.get("/")
def home():
    return {"message": "Welcome to LearnSphere LMS"}
