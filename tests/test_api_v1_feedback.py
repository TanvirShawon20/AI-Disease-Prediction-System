import pytest

from app.extensions import db
from app.models import User, PredictionHistory, PredictionFeedback


def create_authenticated_user(client, username, email):
    """Register a user and return JWT headers and user object."""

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


def create_prediction(user_id):
    """Create a prediction record for feedback testing."""

    prediction = PredictionHistory(
        user_id=user_id,
        predicted_disease="Fungal infection",
        confidence=0.91,
        top_3_predictions=[
            {
                "rank": 1,
                "disease": "Fungal infection",
                "probability": 0.91
            }
        ],
        symptoms={
            "Symptom_1": "itching",
            "Symptom_2": "skin_rash"
        },
        model_version="test-model"
    )

    db.session.add(prediction)
    db.session.commit()

    return prediction


# ============================================================
# TEST 1: Successful feedback submission
# ============================================================

def test_submit_feedback_success(client):

    headers, user = create_authenticated_user(
        client,
        "feedbackuser",
        "feedbackuser@example.com"
    )

    prediction = create_prediction(user.id)

    response = client.post(
        f"/api/v1/feedback/{prediction.id}",
        json={
            "rating": 5,
            "comments": "The prediction information was helpful."
        },
        headers=headers
    )

    assert response.status_code == 201

    data = response.get_json()

    assert data["success"] is True
    assert data["message"] == "Feedback submitted successfully."

    feedback_data = data["feedback"]

    assert feedback_data["prediction_id"] == prediction.id
    assert feedback_data["rating"] == 5
    assert feedback_data["comments"] == (
        "The prediction information was helpful."
    )

    # Verify database persistence.
    feedback = db.session.get(
        PredictionFeedback,
        feedback_data["id"]
    )

    assert feedback is not None
    assert feedback.user_id == user.id
    assert feedback.prediction_id == prediction.id
    assert feedback.created_at is not None


# ============================================================
# TEST 2: Feedback without optional comments
# ============================================================

def test_submit_feedback_without_comments(client):

    headers, user = create_authenticated_user(
        client,
        "nocommentuser",
        "nocomment@example.com"
    )

    prediction = create_prediction(user.id)

    response = client.post(
        f"/api/v1/feedback/{prediction.id}",
        json={
            "rating": 1
        },
        headers=headers
    )

    assert response.status_code == 201

    assert response.get_json()["feedback"]["rating"] == 1
    assert response.get_json()["feedback"]["comments"] is None


# ============================================================
# TEST 3: JWT authentication required
# ============================================================

def test_feedback_requires_jwt(client):

    response = client.post(
        "/api/v1/feedback/1",
        json={
            "rating": 5
        }
    )

    assert response.status_code == 401


# ============================================================
# TEST 4: Reject non-JSON requests
# ============================================================

def test_feedback_rejects_non_json(client):

    headers, user = create_authenticated_user(
        client,
        "nonjsonuser",
        "nonjson@example.com"
    )

    response = client.post(
        "/api/v1/feedback/1",
        data="plain text",
        content_type="text/plain",
        headers=headers
    )

    assert response.status_code == 415


# ============================================================
# TEST 5: Reject non-object JSON
# ============================================================

def test_feedback_rejects_non_object_body(client):

    headers, user = create_authenticated_user(
        client,
        "bodyuser",
        "bodyuser@example.com"
    )

    response = client.post(
        "/api/v1/feedback/1",
        json=["invalid"],
        headers=headers
    )

    assert response.status_code == 400


# ============================================================
# TEST 6: Reject unknown fields
# ============================================================

def test_feedback_rejects_unknown_fields(client):

    headers, user = create_authenticated_user(
        client,
        "unknownfielduser",
        "unknownfield@example.com"
    )

    response = client.post(
        "/api/v1/feedback/1",
        json={
            "rating": 5,
            "unexpected": "value"
        },
        headers=headers
    )

    assert response.status_code == 400

    assert "unexpected" in (
        response.get_json()["fields"]
    )


# ============================================================
# TEST 7: Rating is required
# ============================================================

def test_feedback_requires_rating(client):

    headers, user = create_authenticated_user(
        client,
        "ratinguser",
        "ratinguser@example.com"
    )

    response = client.post(
        "/api/v1/feedback/1",
        json={
            "comments": "Helpful information"
        },
        headers=headers
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Rating is required."


# ============================================================
# TEST 8: Reject invalid ratings
# ============================================================

@pytest.mark.parametrize(
    "rating",
    [0, 6, -1, 1.5, "5", True]
)
def test_feedback_rejects_invalid_rating(client, rating):

    headers, user = create_authenticated_user(
        client,
        "invalidratinguser",
        "invalidrating@example.com"
    )

    response = client.post(
        "/api/v1/feedback/1",
        json={
            "rating": rating
        },
        headers=headers
    )

    assert response.status_code == 400


# ============================================================
# TEST 9: Reject non-string comments
# ============================================================

def test_feedback_rejects_non_string_comments(client):

    headers, user = create_authenticated_user(
        client,
        "commenttypeuser",
        "commenttype@example.com"
    )

    response = client.post(
        "/api/v1/feedback/1",
        json={
            "rating": 5,
            "comments": 123
        },
        headers=headers
    )

    assert response.status_code == 400


# ============================================================
# TEST 10: Reject comments exceeding 2000 characters
# ============================================================

def test_feedback_rejects_long_comments(client):

    headers, user = create_authenticated_user(
        client,
        "longcommentuser",
        "longcomment@example.com"
    )

    response = client.post(
        "/api/v1/feedback/1",
        json={
            "rating": 5,
            "comments": "x" * 2001
        },
        headers=headers
    )

    assert response.status_code == 400

    assert "2000" in response.get_json()["error"]


# ============================================================
# TEST 11: Reject nonexistent prediction
# ============================================================

def test_feedback_prediction_not_found(client):

    headers, user = create_authenticated_user(
        client,
        "notfoundfeedbackuser",
        "notfoundfeedback@example.com"
    )

    response = client.post(
        "/api/v1/feedback/99999",
        json={
            "rating": 5
        },
        headers=headers
    )

    assert response.status_code == 404

    assert response.get_json()["error"] == (
        "Prediction record not found."
    )


# ============================================================
# TEST 12: Prevent feedback on another user's prediction
# ============================================================

def test_user_cannot_review_other_users_prediction(client):

    headers_a, user_a = create_authenticated_user(
        client,
        "feedbackowner",
        "feedbackowner@example.com"
    )

    headers_b, user_b = create_authenticated_user(
        client,
        "feedbackother",
        "feedbackother@example.com"
    )

    prediction = create_prediction(user_a.id)

    response = client.post(
        f"/api/v1/feedback/{prediction.id}",
        json={
            "rating": 5,
            "comments": "Unauthorized feedback attempt"
        },
        headers=headers_b
    )

    assert response.status_code == 404

    assert PredictionFeedback.query.count() == 0


# ============================================================
# TEST 13: Multiple submissions are allowed
# ============================================================

def test_multiple_feedback_submissions_allowed(client):

    headers, user = create_authenticated_user(
        client,
        "multiplefeedbackuser",
        "multiplefeedback@example.com"
    )

    prediction = create_prediction(user.id)

    first_response = client.post(
        f"/api/v1/feedback/{prediction.id}",
        json={
            "rating": 4
        },
        headers=headers
    )

    second_response = client.post(
        f"/api/v1/feedback/{prediction.id}",
        json={
            "rating": 5,
            "comments": "Updated feedback"
        },
        headers=headers
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    feedback_records = PredictionFeedback.query.filter_by(
        prediction_id=prediction.id
    ).all()

    assert len(feedback_records) == 2
