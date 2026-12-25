
from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def create_user_and_login(role):
    user = {
        "full_name": "Progress Test User",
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
            "title": "Progress Testing Course",
            "description": "Course for progress tests",
            "price": 299
        }
    )

    assert response.status_code == 201
    return response.json()


def create_lesson(instructor_headers, course_id, order):
    response = client.post(
        f"/courses/{course_id}/lessons",
        headers=instructor_headers,
        json={
            "title": f"Lesson {order}",
            "content": "Progress testing lesson",
            "video_url": None,
            "order": order
        }
    )

    assert response.status_code == 200
    return response.json()


def enroll_student(student_headers, course_id):
    response = client.post(
        "/enrollments/",
        headers=student_headers,
        json={"course_id": course_id}
    )

    assert response.status_code == 201
    return response.json()


def setup_course_and_student(number_of_lessons=2):
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")

    course = create_course(instructor)

    lessons = []
    for order in range(1, number_of_lessons + 1):
        lesson = create_lesson(instructor, course["id"], order)
        lessons.append(lesson)

    enroll_student(student, course["id"])

    return student, course, lessons


def test_student_can_complete_enrolled_lesson():
    student, course, lessons = setup_course_and_student()

    response = client.post(
        f"/progress/{lessons[0]['id']}/complete",
        headers=student
    )

    assert response.status_code == 201
    assert response.json()["lesson_id"] == lessons[0]["id"]
    assert response.json()["is_completed"] is True


def test_instructor_cannot_complete_lesson():
    instructor = create_user_and_login("instructor")

    response = client.post(
        "/progress/1/complete",
        headers=instructor
    )

    assert response.status_code == 403


def test_complete_nonexistent_lesson():
    student = create_user_and_login("student")

    response = client.post(
        "/progress/999999/complete",
        headers=student
    )

    assert response.status_code == 404


def test_student_cannot_complete_without_enrollment():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")

    course = create_course(instructor)
    lesson = create_lesson(instructor, course["id"], 1)

    response = client.post(
        f"/progress/{lesson['id']}/complete",
        headers=student
    )

    assert response.status_code == 403


def test_duplicate_lesson_completion_not_allowed():
    student, course, lessons = setup_course_and_student()

    first_response = client.post(
        f"/progress/{lessons[0]['id']}/complete",
        headers=student
    )

    second_response = client.post(
        f"/progress/{lessons[0]['id']}/complete",
        headers=student
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_student_can_view_own_progress():
    student, course, lessons = setup_course_and_student()

    client.post(
        f"/progress/{lessons[0]['id']}/complete",
        headers=student
    )

    response = client.get(
        "/progress/my-progress",
        headers=student
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["lesson_id"] == lessons[0]["id"]


def test_student_can_view_course_progress():
    student, course, lessons = setup_course_and_student()

    client.post(
        f"/progress/{lessons[0]['id']}/complete",
        headers=student
    )

    response = client.get(
        f"/progress/course/{course['id']}",
        headers=student
    )

    assert response.status_code == 200

    data = response.json()

    assert data["course_id"] == course["id"]
    assert data["total_lessons"] == 2
    assert data["completed_lessons"] == 1
    assert data["completion_percentage"] == 50.0


def test_course_progress_for_no_completed_lessons():
    student, course, lessons = setup_course_and_student()

    response = client.get(
        f"/progress/course/{course['id']}",
        headers=student
    )

    assert response.status_code == 200
    assert response.json()["completion_percentage"] == 0.0


def test_student_cannot_view_unenrolled_course_progress():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")

    course = create_course(instructor)

    response = client.get(
        f"/progress/course/{course['id']}",
        headers=student
    )

    assert response.status_code == 403


def test_course_progress_for_nonexistent_course():
    student = create_user_and_login("student")

    response = client.get(
        "/progress/course/999999",
        headers=student
    )

    assert response.status_code == 404
