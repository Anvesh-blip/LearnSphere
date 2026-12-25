from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)



def create_user_and_login(role):
    user = {
        "full_name": "Course Test User",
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
            "title": "Python Testing",
            "description": "A course created for automated testing",
            "price": 499
        }
    )

    assert response.status_code == 201
    return response.json()


def test_instructor_can_create_course():
    headers = create_user_and_login("instructor")

    response = client.post(
        "/courses/",
        headers=headers,
        json={
            "title": "Python Basics",
            "description": "Learn Python programming basics",
            "price": 299
        }
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Python Basics"


def test_student_cannot_create_course():
    headers = create_user_and_login("student")

    response = client.post(
        "/courses/",
        headers=headers,
        json={
            "title": "Python Basics",
            "description": "Learn Python programming basics",
            "price": 299
        }
    )

    assert response.status_code == 403


def test_get_existing_course():
    headers = create_user_and_login("instructor")
    course = create_course(headers)

    response = client.get(f"/courses/{course['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == course["id"]


def test_get_nonexistent_course():
    response = client.get("/courses/999999")

    assert response.status_code == 404


def test_instructor_can_update_own_course():
    headers = create_user_and_login("instructor")
    course = create_course(headers)

    response = client.put(
        f"/courses/{course['id']}",
        headers=headers,
        json={
            "title": "Updated Python Course",
            "description": "Updated course description",
            "price": 599
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated Python Course"


def test_other_instructor_cannot_update_course():
    instructor_one = create_user_and_login("instructor")
    instructor_two = create_user_and_login("instructor")

    course = create_course(instructor_one)

    response = client.put(
        f"/courses/{course['id']}",
        headers=instructor_two,
        json={
            "title": "Unauthorized Update",
            "description": "This update should not be allowed",
            "price": 999
        }
    )

    assert response.status_code == 403


def test_other_instructor_cannot_delete_course():
    instructor_one = create_user_and_login("instructor")
    instructor_two = create_user_and_login("instructor")

    course = create_course(instructor_one)

    response = client.delete(
        f"/courses/{course['id']}",
        headers=instructor_two
    )

    assert response.status_code == 403


def test_instructor_can_delete_own_course():
    headers = create_user_and_login("instructor")
    course = create_course(headers)

    response = client.delete(
        f"/courses/{course['id']}",
        headers=headers
    )

    assert response.status_code == 200

    check_response = client.get(f"/courses/{course['id']}")
    assert check_response.status_code == 404