from datetime import timedelta
from flask_jwt_extended import create_access_token


def test_jwt_register_success(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "newjwtuser",
            "email": "newjwtuser@example.com",
            "password": "StrongPass123"
        }
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["user"]["username"] == "newjwtuser"


def test_jwt_register_duplicate_email(client):
    payload = {
        "username": "duplicateuser",
        "email": "duplicate@example.com",
        "password": "StrongPass123"
    }

    first_response = client.post(
        "/api/v1/auth/register",
        json=payload
    )

    second_response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "anotheruser",
            "email": "duplicate@example.com",
            "password": "StrongPass123"
        }
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_jwt_login_success(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "loginuser",
            "email": "loginuser@example.com",
            "password": "StrongPass123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "loginuser@example.com",
            "password": "StrongPass123"
        }
    )

    assert response.status_code == 200
    data = response.get_json()
    assert "access_token" in data
    assert data["token_type"] == "Bearer"


def test_jwt_login_invalid_password(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "wrongpassuser",
            "email": "wrongpass@example.com",
            "password": "StrongPass123"
        }
    )

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "wrongpass@example.com",
            "password": "WrongPassword123"
        }
    )

    assert response.status_code == 401


def test_jwt_profile_with_valid_token(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "profileuser",
            "email": "profileuser@example.com",
            "password": "StrongPass123"
        }
    )

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "profileuser@example.com",
            "password": "StrongPass123"
        }
    )

    token = login_response.get_json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == "profileuser@example.com"


def test_jwt_profile_without_token(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401

    data = response.get_json()

    assert data["success"] is False
    assert data["message"] == "Authentication token is required."


def test_jwt_profile_with_invalid_token(client):
    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": "Bearer invalid.token.value"
        }
    )

    assert response.status_code == 401

    data = response.get_json()

    assert data["success"] is False
    assert data["message"] == "Invalid authentication token."


def test_jwt_profile_with_expired_token(app, client):
    with app.app_context():
        expired_token = create_access_token(
            identity="1",
            expires_delta=timedelta(seconds=-1)
        )

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {expired_token}"
        }
    )

    assert response.status_code == 401

    data = response.get_json()

    assert data["success"] is False
    assert data["message"] == (
        "Authentication token has expired. Please log in again."
    )
