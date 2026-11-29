from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.extensions import db, cache
from app.models import User, PredictionHistory, PredictionFeedback

from app.services.analytics_service import (
    invalidate_user_analytics_cache,
    get_analytics_summary
)


# ============================================================
# HELPER: Create authenticated user
# ============================================================

def create_authenticated_user(client, username, email):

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


# ============================================================
# HELPER: Clear analytics cache for one user
# ============================================================

def clear_analytics_cache(user_id):

    cache.delete(
        f"analytics:v1:summary:{user_id}"
    )

    cache.delete(
        f"analytics:v1:models:{user_id}"
    )

    for days in (7, 30, 90):
        cache.delete(
            f"analytics:v1:trends:{user_id}:{days}"
        )


# ============================================================
# HELPER: Create prediction history
# ============================================================

def create_prediction(
    user_id,
    disease,
    confidence=0.85,
    model_version="test-model",
    created_at=None
):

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
            "Symptom_1": "itching"
        },
        model_version=model_version,
        created_at=(
            created_at
            if created_at is not None
            else datetime.now(timezone.utc)
        )
    )

    db.session.add(record)
    db.session.commit()

    return record


# ============================================================
# HELPER: Create feedback
# ============================================================

def create_feedback(user_id, prediction_id, rating):

    feedback = PredictionFeedback(
        user_id=user_id,
        prediction_id=prediction_id,
        rating=rating,
        comments="Analytics test feedback"
    )

    db.session.add(feedback)
    db.session.commit()

    return feedback


# ============================================================
# TEST 1: Analytics summary calculations
# ============================================================

def test_analytics_summary_calculations(client):

    headers, user = create_authenticated_user(
        client,
        "analyticsuser",
        "analyticsuser@example.com"
    )

    clear_analytics_cache(user.id)

    first = create_prediction(
        user.id,
        "Fungal infection",
        0.80
    )

    second = create_prediction(
        user.id,
        "Fungal infection",
        0.90
    )

    third = create_prediction(
        user.id,
        "Allergy",
        0.70
    )

    create_feedback(user.id, first.id, 5)
    create_feedback(user.id, second.id, 3)
    create_feedback(user.id, third.id, None)

    response = client.get(
        "/api/v1/analytics/summary",
        headers=headers
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["success"] is True

    summary = data["summary"]

    assert summary["total_predictions"] == 3

    assert summary["average_confidence"] == 0.80

    assert summary["total_feedback"] == 3

    assert summary["average_rating"] == 4.0

    assert summary["top_diseases"][0] == {
        "disease": "Fungal infection",
        "count": 2
    }


# ============================================================
# TEST 2: Empty analytics summary
# ============================================================

def test_analytics_summary_empty_database(client):

    headers, user = create_authenticated_user(
        client,
        "emptyanalytics",
        "emptyanalytics@example.com"
    )

    clear_analytics_cache(user.id)

    response = client.get(
        "/api/v1/analytics/summary",
        headers=headers
    )

    assert response.status_code == 200

    summary = response.get_json()["summary"]

    assert summary["total_predictions"] == 0
    assert summary["average_confidence"] is None
    assert summary["top_diseases"] == []
    assert summary["total_feedback"] == 0
    assert summary["average_rating"] is None


# ============================================================
# TEST 3: Summary requires JWT
# ============================================================

def test_analytics_summary_requires_jwt(client):

    response = client.get(
        "/api/v1/analytics/summary"
    )

    assert response.status_code == 401


# ============================================================
# TEST 4: Analytics are user-specific
# ============================================================

def test_analytics_summary_user_isolation(client):

    headers_a, user_a = create_authenticated_user(
        client,
        "analyticsusera",
        "analyticsa@example.com"
    )

    headers_b, user_b = create_authenticated_user(
        client,
        "analyticsuserb",
        "analyticsb@example.com"
    )

    clear_analytics_cache(user_a.id)
    clear_analytics_cache(user_b.id)

    create_prediction(user_a.id, "Fungal infection")
    create_prediction(user_a.id, "Allergy")

    create_prediction(user_b.id, "Malaria")

    response = client.get(
        "/api/v1/analytics/summary",
        headers=headers_b
    )

    assert response.status_code == 200

    summary = response.get_json()["summary"]

    assert summary["total_predictions"] == 1

    assert summary["top_diseases"][0]["disease"] == "Malaria"


# ============================================================
# TEST 5: Prediction trends
# ============================================================

def test_analytics_prediction_trends(client):

    headers, user = create_authenticated_user(
        client,
        "trenduser",
        "trenduser@example.com"
    )

    clear_analytics_cache(user.id)

    today = datetime.now(timezone.utc)

    yesterday = today - timedelta(days=1)

    three_days_ago = today - timedelta(days=3)

    eight_days_ago = today - timedelta(days=8)

    create_prediction(
        user.id,
        "Fungal infection",
        0.80,
        created_at=today
    )

    create_prediction(
        user.id,
        "Allergy",
        0.90,
        created_at=today - timedelta(hours=1)
    )

    create_prediction(
        user.id,
        "Malaria",
        0.70,
        created_at=yesterday
    )

    create_prediction(
        user.id,
        "Disease outside range",
        0.75,
        created_at=eight_days_ago
    )

    response = client.get(
        "/api/v1/analytics/trends?days=7",
        headers=headers
    )

    assert response.status_code == 200

    data = response.get_json()

    trends = data["trends"]

    assert trends["days"] == 7

    assert len(trends["items"]) == 7

    assert trends["total_predictions"] == 3

    assert trends["items"][-1]["prediction_count"] == 2

    assert trends["items"][-2]["prediction_count"] == 1

    assert trends["items"][-1]["average_confidence"] == 0.85


# ============================================================
# TEST 6: Trends require JWT
# ============================================================

def test_analytics_trends_requires_jwt(client):

    response = client.get(
        "/api/v1/analytics/trends?days=7"
    )

    assert response.status_code == 401


# ============================================================
# TEST 7: Reject invalid trends periods
# ============================================================

@pytest.mark.parametrize(
    "days",
    [
        "abc",
        "0",
        "14",
        "91"
    ]
)
def test_analytics_trends_reject_invalid_days(client, days):

    headers, user = create_authenticated_user(
        client,
        "invalidtrenduser",
        "invalidtrend@example.com"
    )

    response = client.get(
        f"/api/v1/analytics/trends?days={days}",
        headers=headers
    )

    assert response.status_code == 400


# ============================================================
# TEST 8: Model analytics when model is unavailable
# ============================================================

def test_analytics_models_unavailable(
    client,
    monkeypatch,
    tmp_path
):

    import app.services.analytics_service as service

    headers, user = create_authenticated_user(
        client,
        "modelmissinguser",
        "modelmissing@example.com"
    )

    clear_analytics_cache(user.id)

    create_prediction(
        user.id,
        "Fungal infection",
        model_version="v1"
    )

    monkeypatch.setattr(
        service,
        "MODEL_PATH",
        tmp_path / "missing_model.pkl"
    )

    response = client.get(
        "/api/v1/analytics/models",
        headers=headers
    )

    assert response.status_code == 200

    model = response.get_json()["model"]

    assert model["available"] is False
    assert model["number_of_classes"] is None
    assert model["recorded_model_versions"] == ["v1"]


# ============================================================
# TEST 9: Model analytics when model is available
# ============================================================

def test_analytics_models_available(
    client,
    monkeypatch,
    tmp_path
):

    import app.services.analytics_service as service

    headers, user = create_authenticated_user(
        client,
        "modelavailableuser",
        "modelavailable@example.com"
    )

    clear_analytics_cache(user.id)

    create_prediction(
        user.id,
        "Fungal infection",
        model_version="v1"
    )

    create_prediction(
        user.id,
        "Allergy",
        model_version="v2"
    )

    fake_model_path = tmp_path / "fake_model.pkl"

    fake_model_path.write_bytes(b"test")

    fake_model = SimpleNamespace(
        named_steps={
            "model": SimpleNamespace(
                classes_=["Disease A", "Disease B", "Disease C"]
            )
        }
    )

    monkeypatch.setattr(
        service,
        "MODEL_PATH",
        fake_model_path
    )

    monkeypatch.setattr(
        service,
        "load_model",
        lambda: fake_model
    )

    response = client.get(
        "/api/v1/analytics/models",
        headers=headers
    )

    assert response.status_code == 200

    model = response.get_json()["model"]

    assert model["available"] is True
    assert model["artifact"] == "fake_model.pkl"
    assert model["number_of_classes"] == 3
    assert model["recorded_model_versions"] == ["v1", "v2"]


# ============================================================
# TEST 10: Models endpoint requires JWT
# ============================================================

def test_analytics_models_requires_jwt(client):

    response = client.get(
        "/api/v1/analytics/models"
    )

    assert response.status_code == 401


# ============================================================
# TEST 11: Cache invalidation
# ============================================================

def test_analytics_cache_invalidation(client):

    headers, user = create_authenticated_user(
        client,
        "cacheuser",
        "cacheuser@example.com"
    )

    clear_analytics_cache(user.id)

    create_prediction(
        user.id,
        "Fungal infection"
    )

    # First request calculates and caches the summary.
    first_summary = get_analytics_summary(user.id)

    assert first_summary["total_predictions"] == 1

    # Insert another prediction without invalidating the cache.
    create_prediction(
        user.id,
        "Allergy"
    )

    # Cached value is still returned.
    cached_summary = get_analytics_summary(user.id)

    assert cached_summary["total_predictions"] == 1

    # Invalidate cache after the database update.
    invalidate_user_analytics_cache(user.id)

    # The next request must calculate fresh statistics.
    updated_summary = get_analytics_summary(user.id)

    assert updated_summary["total_predictions"] == 2

    response = client.get(
        "/api/v1/analytics/summary",
        headers=headers
    )

    assert response.status_code == 200

    assert response.get_json()["summary"]["total_predictions"] == 2
