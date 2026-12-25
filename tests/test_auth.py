from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def create_user_data():
    return {
        "full_name": "Test Student",
        "email": f"student_{uuid4().hex}@example.com",
        "password": "TestPass@123",
        "role": "student"
    }


def test_register_user():
    user = create_user_data()

    response = client.post("/auth/register", json=user)

    assert response.status_code == 201
    assert response.json()["email"] == user["email"]
    assert "hashed_password" not in response.json()


def test_duplicate_email():
    user = create_user_data()

    first_response = client.post("/auth/register", json=user)
    second_response = client.post("/auth/register", json=user)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_invalid_role():
    user = create_user_data()
    user["role"] = "admin"

    response = client.post("/auth/register", json=user)

    assert response.status_code == 422


def test_short_password():
    user = create_user_data()
    user["password"] = "123"

    response = client.post("/auth/register", json=user)

    assert response.status_code == 422

def test_public_registration_cannot_create_instructor():
    user = create_user_data()
    user["role"] = "instructor"

    response = client.post("/auth/register", json=user)

    assert response.status_code == 422