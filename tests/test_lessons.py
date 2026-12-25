
from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)



def create_user_and_login(role):
    user = {
        "full_name": "Lesson Test User",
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

def create_course(headers):
    response = client.post(
        "/courses/",
        headers=headers,
        json={
            "title": "Lesson Testing Course",
            "description": "Course for lesson tests",
            "price": 299
        }
    )

    assert response.status_code == 201
    return response.json()


def create_lesson(headers, course_id):
    response = client.post(
        f"/courses/{course_id}/lessons",
        headers=headers,
        json={
            "title": "Introduction to Python",
            "content": "Learn Python basics",
            "video_url": "https://example.com/python",
            "order": 1
        }
    )

    assert response.status_code == 200
    return response.json()


def test_instructor_can_create_lesson():
    headers = create_user_and_login("instructor")
    course = create_course(headers)

    response = client.post(
        f"/courses/{course['id']}/lessons",
        headers=headers,
        json={
            "title": "Python Introduction",
            "content": "Learn Python",
            "video_url": None,
            "order": 1
        }
    )

    assert response.status_code == 200
    assert response.json()["course_id"] == course["id"]


def test_student_cannot_create_lesson():
    instructor = create_user_and_login("instructor")
    student = create_user_and_login("student")
    course = create_course(instructor)

    response = client.post(
        f"/courses/{course['id']}/lessons",
        headers=student,
        json={
            "title": "Unauthorized Lesson",
            "content": "Student should not create this",
            "video_url": None,
            "order": 1
        }
    )

    assert response.status_code == 403


def test_other_instructor_cannot_create_lesson():
    instructor_one = create_user_and_login("instructor")
    instructor_two = create_user_and_login("instructor")
    course = create_course(instructor_one)

    response = client.post(
        f"/courses/{course['id']}/lessons",
        headers=instructor_two,
        json={
            "title": "Unauthorized Lesson",
            "content": "Not the course owner",
            "video_url": None,
            "order": 1
        }
    )

    assert response.status_code == 403


def test_create_lesson_with_invalid_order():
    headers = create_user_and_login("instructor")
    course = create_course(headers)

    response = client.post(
        f"/courses/{course['id']}/lessons",
        headers=headers,
        json={
            "title": "Invalid Lesson",
            "content": "Invalid order",
            "video_url": None,
            "order": 0
        }
    )

    assert response.status_code == 422


def test_get_nonexistent_lesson():
    headers = create_user_and_login("instructor")

    response = client.get(
        "/courses/lessons/999999",
        headers=headers
    )

    assert response.status_code == 404

def test_instructor_can_delete_own_lesson():
    headers = create_user_and_login("instructor")
    course = create_course(headers)
    lesson = create_lesson(headers, course["id"])

    response = client.delete(
        f"/courses/lessons/{lesson['id']}",
        headers=headers
    )

    assert response.status_code == 200

    check_response = client.get(
        f"/courses/lessons/{lesson['id']}",
        headers=headers
    )

    assert check_response.status_code == 404
def test_other_instructor_cannot_update_lesson():
    instructor_one = create_user_and_login("instructor")
    instructor_two = create_user_and_login("instructor")
    course = create_course(instructor_one)
    lesson = create_lesson(instructor_one, course["id"])

    response = client.put(
        f"/courses/lessons/{lesson['id']}",
        headers=instructor_two,
        json={
            "title": "Unauthorized Update",
            "content": "Should not be allowed",
            "video_url": None,
            "order": 2
        }
    )

    assert response.status_code == 403


def test_other_instructor_cannot_delete_lesson():
    instructor_one = create_user_and_login("instructor")
    instructor_two = create_user_and_login("instructor")
    course = create_course(instructor_one)
    lesson = create_lesson(instructor_one, course["id"])

    response = client.delete(
        f"/courses/lessons/{lesson['id']}",
        headers=instructor_two
    )

    assert response.status_code == 403


def test_instructor_can_delete_own_lesson():
    headers = create_user_and_login("instructor")
    course = create_course(headers)
    lesson = create_lesson(headers, course["id"])

    response = client.delete(
        f"/courses/lessons/{lesson['id']}",
        headers=headers
    )

    assert response.status_code == 200

    check_response = client.get(
        f"/courses/lessons/{lesson['id']}",
        headers=headers
    )

    assert check_response.status_code == 404