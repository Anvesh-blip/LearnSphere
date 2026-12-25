from datetime import datetime, timedelta, timezone
import jwt
from app.core.config import SECRET_KEY, ALGORITHM
from uuid import uuid4
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def create_test_user():
    user = {
        "full_name": "Login Test Student",
        "email": f"login_{uuid4().hex}@example.com",
        "password": "TestPass@123",
        "role": "student"
    }

    register_response = client.post("/auth/register", json=user)

    assert register_response.status_code == 201

    return user


def test_login_success():
    user = create_test_user()

    response = client.post(
        "/auth/login",
        json={
            "email": user["email"],
            "password": user["password"]
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password():
    user = create_test_user()

    response = client.post(
        "/auth/login",
        json={
            "email": user["email"],
            "password": "WrongPass@123"
        }
    )

    assert response.status_code == 401


def test_login_nonexistent_user():
    response = client.post(
        "/auth/login",
        json={
            "email": "not_registered@example.com",
            "password": "TestPass@123"
        }
    )

    assert response.status_code == 401


def test_login_inactive_user():
    user = create_test_user()

    from app.db.database import SessionLocal
    from app.models.user import User

    db = SessionLocal()

    try:
        db_user = db.query(User).filter(
            User.email == user["email"]
        ).first()

        db_user.is_active = False
        db.commit()
    finally:
        db.close()

    response = client.post(
        "/auth/login",
        json={
            "email": user["email"],
            "password": user["password"]
        }
    )

    assert response.status_code == 403

def test_users_me_without_token():
    response = client.get("/users/me")

    assert response.status_code == 401

def test_users_me_with_invalid_token():
    response = client.get(
        "/users/me",
        headers={"Authorization": "Bearer invalid_token"}
    )

    assert response.status_code == 401

def test_users_me_with_expired_token():
    expired_payload = {
        "sub": "1",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=5)
    }

    expired_token = jwt.encode(
        expired_payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {expired_token}"}
    )

    assert response.status_code == 401