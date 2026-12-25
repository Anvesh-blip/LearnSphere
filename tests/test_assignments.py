
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import assignments as assignment_router


client = TestClient(app)


# ISOLATE UPLOAD DIRECTORY FOR EACH TEST
@pytest.fixture(autouse=True)
def isolate_upload_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(
        assignment_router,
        "UPLOAD_DIR",
        tmp_path
    )


# CREATE USER AND LOGIN

def create_user_and_login(role):
    user = {
        "full_name": "Assignment Test User",
        "email": f"{role}_{uuid4().hex}@example.com",
        "password": "TestPass@123",
        "role": role
    }

    if role == "student":
        register_response = client.post(
            "/auth/register",
            json=user
        )
        assert register_response.status_code == 201

    else:
        from app.db.database import SessionLocal
        from app.models.user import User
        from pwdlib import PasswordHash

        password_hash = PasswordHash.recommended()
        db = SessionLocal()

        try:
            new_user = User(
                full_name=user["full_name"],
                email=user["email"],
                hashed_password=password_hash.hash(user["password"]),
                role=role,
                is_active=True
            )

            db.add(new_user)
            db.commit()
        finally:
            db.close()

    login_response = client.post(
        "/auth/login",
        json={
            "email": user["email"],
            "password": user["password"]
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


# CREATE COURSE
def create_course(instructor_headers):
    response = client.post(
        "/courses/",
        headers=instructor_headers,
        json={
            "title": "Assignment Testing Course",
            "description": "Course created for assignment tests",
            "price": 299
        }
    )

    assert response.status_code == 201

    return response.json()


# PUBLISH COURSE
def publish_course(instructor_headers, course_id):
    response = client.post(
        f"/courses/{course_id}/publish",
        headers=instructor_headers
    )

    assert response.status_code == 200

    return response.json()


# ENROLL STUDENT
def enroll_student(student_headers, course_id):
    response = client.post(
        "/enrollments/",
        headers=student_headers,
        json={
            "course_id": course_id
        }
    )

    assert response.status_code == 201

    return response.json()


# CREATE ASSIGNMENT
def create_assignment(instructor_headers, course_id):
    response = client.post(
        f"/courses/{course_id}/assignments",
        headers=instructor_headers,
        json={
            "title": "Python Programming Assignment",
            "description": "Write a Python program to solve a problem.",
            "due_date": (
                datetime.now(timezone.utc) + timedelta(days=7)
            ).isoformat(),
            "max_marks": 100
        }
    )

    assert response.status_code == 201

    return response.json()


# SUBMIT ASSIGNMENT
def submit_assignment(student_headers, assignment_id):
    response = client.post(
        f"/courses/assignments/{assignment_id}/submit",
        headers=student_headers,
        files={
            "file": (
                "answer.txt",
                b"print('Hello, LearnSphere!')",
                "text/plain"
            )
        }
    )

    assert response.status_code == 201

    return response.json()


# CREATE COMPLETE ASSIGNMENT SCENARIO
def create_complete_assignment_scenario():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")

    course = create_course(instructor)

    publish_course(
        instructor,
        course["id"]
    )

    enroll_student(
        student,
        course["id"]
    )

    assignment = create_assignment(
        instructor,
        course["id"]
    )

    submission = submit_assignment(
        student,
        assignment["id"]
    )

    return (
        instructor,
        student,
        course,
        assignment,
        submission
    )


# TEST 1: INSTRUCTOR CAN REVIEW ASSIGNMENT
def test_instructor_can_review_assignment_submission():
    (
        instructor,
        student,
        course,
        assignment,
        submission
    ) = create_complete_assignment_scenario()

    response = client.put(
        f"/courses/assignments/submissions/{submission['id']}/review",
        headers=instructor,
        json={
            "marks_obtained": 85,
            "feedback": "Good work. Your implementation is correct."
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["marks_obtained"] == 85

    assert data["feedback"] == (
        "Good work. Your implementation is correct."
    )

    assert data["reviewed_at"] is not None


# TEST 2: INSTRUCTOR CANNOT AWARD MORE THAN MAXIMUM MARKS
def test_instructor_cannot_award_more_than_maximum_marks():
    (
        instructor,
        student,
        course,
        assignment,
        submission
    ) = create_complete_assignment_scenario()

    response = client.put(
        f"/courses/assignments/submissions/{submission['id']}/review",
        headers=instructor,
        json={
            "marks_obtained": 101,
            "feedback": "Invalid marks"
        }
    )

    assert response.status_code == 422


# TEST 3: ANOTHER INSTRUCTOR CANNOT REVIEW SUBMISSION
def test_other_instructor_cannot_review_submission():
    (
        instructor,
        student,
        course,
        assignment,
        submission
    ) = create_complete_assignment_scenario()

    another_instructor = create_user_and_login("instructor")

    response = client.put(
        f"/courses/assignments/submissions/{submission['id']}/review",
        headers=another_instructor,
        json={
            "marks_obtained": 80,
            "feedback": "Unauthorized review"
        }
    )

    assert response.status_code == 403


# TEST 4: STUDENT CAN VIEW OWN GRADED SUBMISSION
def test_student_can_view_own_graded_submission():
    (
        instructor,
        student,
        course,
        assignment,
        submission
    ) = create_complete_assignment_scenario()

    review_response = client.put(
        f"/courses/assignments/submissions/{submission['id']}/review",
        headers=instructor,
        json={
            "marks_obtained": 90,
            "feedback": "Excellent work."
        }
    )

    assert review_response.status_code == 200

    response = client.get(
        f"/courses/assignments/{assignment['id']}/my-submission",
        headers=student
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == submission["id"]
    assert data["marks_obtained"] == 90
    assert data["feedback"] == "Excellent work."
    assert data["reviewed_at"] is not None


# TEST 5: STUDENT CANNOT VIEW ANOTHER STUDENT'S SUBMISSION
def test_student_cannot_view_another_students_submission():
    (
        instructor,
        student_one,
        course,
        assignment,
        submission
    ) = create_complete_assignment_scenario()

    student_two = create_user_and_login("student")

    # Student two is enrolled but has not submitted.
    enroll_student(
        student_two,
        course["id"]
    )

    response = client.get(
        f"/courses/assignments/{assignment['id']}/my-submission",
        headers=student_two
    )

    # The endpoint returns only the logged-in student's submission.
    assert response.status_code == 404


# TEST 6: STUDENT CANNOT VIEW SUBMISSION WITHOUT ENROLLMENT
def test_student_cannot_view_submission_without_enrollment():
    (
        instructor,
        student,
        course,
        assignment,
        submission
    ) = create_complete_assignment_scenario()

    another_student = create_user_and_login("student")

    response = client.get(
        f"/courses/assignments/{assignment['id']}/my-submission",
        headers=another_student
    )

    assert response.status_code == 403


# TEST 7: NONEXISTENT ASSIGNMENT RETURNS 404
def test_student_gets_404_when_assignment_does_not_exist():
    student = create_user_and_login("student")

    response = client.get(
        "/courses/assignments/999999/my-submission",
        headers=student
    )

    assert response.status_code == 404
