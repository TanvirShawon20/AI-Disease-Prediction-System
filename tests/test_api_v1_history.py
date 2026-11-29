import pytest

from app.extensions import db
from app.models import User, PredictionHistory


def create_authenticated_user(client, username, email):
    """Register and authenticate a test user."""

    registration = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": email,
            "password": "StrongPass123"
        }
    )

    assert registration.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": "StrongPass123"
        }
    )

    assert login.status_code == 200

    token = login.get_json()["access_token"]

    user = User.query.filter_by(email=email).first()

    return {
        "Authorization": f"Bearer {token}"
    }, user


def create_prediction(user_id, disease, confidence=0.85):
    """Create a prediction-history record for testing."""

    record = PredictionHistory(
        user_id=user_id,
        predicted_disease=disease,
        confidence=confidence,
        top_3_predictions=[
            {
                "rank": 1,
                "disease": disease,
                "probability": confidence
            }
        ],
        symptoms={
            "Symptom_1": "itching",
            "Symptom_2": "skin_rash"
        },
        model_version="test-model"
    )

    db.session.add(record)
    db.session.commit()

    return record


# ============================================================
# TEST 1: Retrieve prediction history with pagination
# ============================================================

def test_get_prediction_history_with_pagination(client):

    headers, user = create_authenticated_user(
        client,
        "historyuser",
        "historyuser@example.com"
    )

    create_prediction(user.id, "Fungal infection")
    create_prediction(user.id, "Allergy")
    create_prediction(user.id, "Malaria")

    response = client.get(
        "/api/v1/history?page=1&per_page=2",
        headers=headers
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["success"] is True
    assert len(data["items"]) == 2

    pagination = data["pagination"]

    assert pagination["page"] == 1
    assert pagination["per_page"] == 2
    assert pagination["total"] == 3
    assert pagination["pages"] == 2
    assert pagination["has_next"] is True
    assert pagination["has_prev"] is False

    # Newest prediction should appear first.
    assert data["items"][0]["predicted_disease"] == "Malaria"


# ============================================================
# TEST 2: Retrieve second page
# ============================================================

def test_get_prediction_history_second_page(client):

    headers, user = create_authenticated_user(
        client,
        "pageuser",
        "pageuser@example.com"
    )

    create_prediction(user.id, "Disease A")
    create_prediction(user.id, "Disease B")
    create_prediction(user.id, "Disease C")

    response = client.get(
        "/api/v1/history?page=2&per_page=2",
        headers=headers
    )

    assert response.status_code == 200

    data = response.get_json()

    assert len(data["items"]) == 1

    assert data["pagination"]["page"] == 2
    assert data["pagination"]["has_prev"] is True
    assert data["pagination"]["has_next"] is False


# ============================================================
# TEST 3: User can only see their own prediction history
# ============================================================

def test_history_is_user_specific(client):

    headers_a, user_a = create_authenticated_user(
        client,
        "historyusera",
        "historya@example.com"
    )

    headers_b, user_b = create_authenticated_user(
        client,
        "historyuserb",
        "historyb@example.com"
    )

    create_prediction(user_a.id, "Fungal infection")
    create_prediction(user_b.id, "Malaria")

    response = client.get(
        "/api/v1/history",
        headers=headers_a
    )

    assert response.status_code == 200

    data = response.get_json()

    assert len(data["items"]) == 1

    assert (
        data["items"][0]["predicted_disease"]
        == "Fungal infection"
    )


# ============================================================
# TEST 4: History endpoint requires JWT
# ============================================================

def test_history_requires_jwt(client):

    response = client.get("/api/v1/history")

    assert response.status_code == 401


# ============================================================
# TEST 5: Invalid pagination parameters
# ============================================================

@pytest.mark.parametrize(
    "query",
    [
        "?page=abc",
        "?page=0",
        "?per_page=0",
        "?per_page=51"
    ]
)
def test_history_rejects_invalid_pagination(client, query):

    headers, user = create_authenticated_user(
        client,
        "invalidpageuser",
        "invalidpage@example.com"
    )

    response = client.get(
        f"/api/v1/history{query}",
        headers=headers
    )

    assert response.status_code == 400


# ============================================================
# TEST 6: Retrieve individual prediction
# ============================================================

def test_get_prediction_detail_success(client):

    headers, user = create_authenticated_user(
        client,
        "detailuser",
        "detailuser@example.com"
    )

    record = create_prediction(
        user.id,
        "Fungal infection",
        0.91
    )

    response = client.get(
        f"/api/v1/history/{record.id}",
        headers=headers
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["success"] is True

    item = data["item"]

    assert item["id"] == record.id
    assert item["predicted_disease"] == "Fungal infection"
    assert item["confidence"] == 0.91
    assert item["model_version"] == "test-model"


# ============================================================
# TEST 7: Individual prediction requires JWT
# ============================================================

def test_prediction_detail_requires_jwt(client):

    response = client.get("/api/v1/history/1")

    assert response.status_code == 401


# ============================================================
# TEST 8: Nonexistent prediction returns 404
# ============================================================

def test_prediction_detail_not_found(client):

    headers, user = create_authenticated_user(
        client,
        "notfounduser",
        "notfound@example.com"
    )

    response = client.get(
        "/api/v1/history/99999",
        headers=headers
    )

    assert response.status_code == 404

    assert response.get_json()["error"] == (
        "Prediction record not found."
    )


# ============================================================
# TEST 9: User cannot access another user's prediction
# ============================================================

def test_user_cannot_access_other_users_prediction(client):

    headers_a, user_a = create_authenticated_user(
        client,
        "owneruser",
        "owner@example.com"
    )

    headers_b, user_b = create_authenticated_user(
        client,
        "otheruser",
        "other@example.com"
    )

    record = create_prediction(
        user_a.id,
        "Fungal infection"
    )

    # User B attempts to access User A's prediction.
    response = client.get(
        f"/api/v1/history/{record.id}",
        headers=headers_b
    )

    assert response.status_code == 404

    assert response.get_json()["error"] == (
        "Prediction record not found."
    )
