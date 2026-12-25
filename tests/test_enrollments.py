
from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def create_user_and_login(role):
    user = {
        "full_name": "Enrollment Test User",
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

def create_course(instructor_headers):
    response = client.post(
        "/courses/",
        headers=instructor_headers,
        json={
            "title": "Enrollment Testing Course",
            "description": "Course for enrollment tests",
            "price": 299
        }
    )

    assert response.status_code == 201
    return response.json()


def enroll_student(student_headers, course_id):
    response = client.post(
        "/enrollments/",
        headers=student_headers,
        json={"course_id": course_id}
    )

    assert response.status_code == 201
    return response.json()


def test_student_can_enroll_in_course():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")
    course = create_course(instructor)

    response = client.post(
        "/enrollments/",
        headers=student,
        json={"course_id": course["id"]}
    )

    assert response.status_code == 201
    assert response.json()["course_id"] == course["id"]


def test_instructor_cannot_enroll_in_course():
    instructor = create_user_and_login("instructor")
    course = create_course(instructor)

    response = client.post(
        "/enrollments/",
        headers=instructor,
        json={"course_id": course["id"]}
    )

    assert response.status_code == 403


def test_enroll_in_nonexistent_course():
    student = create_user_and_login("student")

    response = client.post(
        "/enrollments/",
        headers=student,
        json={"course_id": 999999}
    )

    assert response.status_code == 404


def test_duplicate_enrollment_not_allowed():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")
    course = create_course(instructor)

    enroll_student(student, course["id"])

    response = client.post(
        "/enrollments/",
        headers=student,
        json={"course_id": course["id"]}
    )

    assert response.status_code == 409


def test_student_can_view_own_enrollments():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")
    course = create_course(instructor)

    enroll_student(student, course["id"])

    response = client.get(
        "/enrollments/my-courses",
        headers=student
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["course_id"] == course["id"]


def test_student_can_view_own_enrollment():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")
    course = create_course(instructor)

    enrollment = enroll_student(student, course["id"])

    response = client.get(
        f"/enrollments/{enrollment['id']}",
        headers=student
    )

    assert response.status_code == 200
    assert response.json()["id"] == enrollment["id"]


def test_student_cannot_view_another_students_enrollment():
    instructor = create_user_and_login("instructor")
    student_one = create_user_and_login("student")
    student_two = create_user_and_login("student")
    course = create_course(instructor)

    enrollment = enroll_student(student_one, course["id"])

    response = client.get(
        f"/enrollments/{enrollment['id']}",
        headers=student_two
    )

    assert response.status_code == 404


def test_student_can_cancel_own_enrollment():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")
    course = create_course(instructor)

    enrollment = enroll_student(student, course["id"])

    response = client.delete(
        f"/enrollments/{enrollment['id']}",
        headers=student
    )

    assert response.status_code == 200

    check_response = client.get(
        f"/enrollments/{enrollment['id']}",
        headers=student
    )

    assert check_response.status_code == 404


def test_student_cannot_cancel_another_students_enrollment():
    instructor = create_user_and_login("instructor")
    student_one = create_user_and_login("student")
    student_two = create_user_and_login("student")
    course = create_course(instructor)

    enrollment = enroll_student(student_one, course["id"])

    response = client.delete(
        f"/enrollments/{enrollment['id']}",
        headers=student_two
    )

    assert response.status_code == 404


def test_instructor_cannot_view_student_enrollments():
    instructor = create_user_and_login("instructor")

    response = client.get(
        "/enrollments/my-courses",
        headers=instructor
    )

    assert response.status_code == 403
