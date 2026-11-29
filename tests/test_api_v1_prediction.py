from app.models import User, PredictionHistory


VALID_SYMPTOMS = {
    "Symptom_1": "itching",
    "Symptom_2": "skin_rash",
    "Symptom_3": "nodal_skin_eruptions"
}


FAKE_PREDICTION = {
    "disease": "Fungal infection",
    "confidence": 0.91,
    "is_confident": True,
    "threshold": 0.60,
    "top_3": [
        {
            "rank": 1,
            "disease": "Fungal infection",
            "probability": 0.91
        },
        {
            "rank": 2,
            "disease": "Allergy",
            "probability": 0.06
        },
        {
            "rank": 3,
            "disease": "Drug Reaction",
            "probability": 0.03
        }
    ]
}


def get_auth_headers(client):
    """Register a test user and return JWT headers."""

    registration_response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "predictionuser",
            "email": "predictionuser@example.com",
            "password": "StrongPass123"
        }
    )

    assert registration_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": "predictionuser@example.com",
            "password": "StrongPass123"
        }
    )

    assert login_response.status_code == 200

    token = login_response.get_json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def test_prediction_success_and_history(
    app, client, monkeypatch
):
    """Test prediction response and database persistence."""

    headers = get_auth_headers(client)

    received_symptoms = {}

    def fake_predictor(symptoms):
        received_symptoms.update(symptoms)
        return FAKE_PREDICTION

    monkeypatch.setattr(
        "app.api_v1.prediction.predict_disease",
        fake_predictor
    )

    response = client.post(
        "/api/v1/predict",
        json={"symptoms": VALID_SYMPTOMS},
        headers=headers
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["message"] == (
        "Prediction completed successfully."
    )

    assert data["prediction"]["disease"] == (
        "Fungal infection"
    )

    assert data["prediction"]["confidence"] == 0.91

    assert len(data["prediction"]["top_3"]) == 3

    assert "prediction_id" in data

    assert "not a medical diagnosis" in data["disclaimer"]

    # Confirm cleaned symptoms reached the ML predictor.
    assert received_symptoms == VALID_SYMPTOMS

    # Confirm the prediction was stored.
    history = PredictionHistory.query.filter_by(
        id=data["prediction_id"]
    ).first()

    assert history is not None

    user = User.query.filter_by(
        email="predictionuser@example.com"
    ).first()

    assert user is not None
    assert history.user_id == user.id

    assert history.predicted_disease == "Fungal infection"
    assert history.confidence == 0.91
    assert history.symptoms == VALID_SYMPTOMS


def test_prediction_requires_jwt(client):

    response = client.post(
        "/api/v1/predict",
        json={"symptoms": VALID_SYMPTOMS}
    )

    assert response.status_code == 401


def test_prediction_rejects_non_json(client):

    headers = get_auth_headers(client)

    response = client.post(
        "/api/v1/predict",
        data="plain text",
        content_type="text/plain",
        headers=headers
    )

    assert response.status_code == 415


def test_prediction_rejects_non_object_body(client):

    headers = get_auth_headers(client)

    response = client.post(
        "/api/v1/predict",
        json=["itching", "skin_rash"],
        headers=headers
    )

    assert response.status_code == 400


def test_prediction_requires_symptom_object(client):

    headers = get_auth_headers(client)

    response = client.post(
        "/api/v1/predict",
        json={},
        headers=headers
    )

    assert response.status_code == 400
    assert "symptoms" in response.get_json()["error"]


def test_prediction_rejects_invalid_symptom_type(client):

    headers = get_auth_headers(client)

    response = client.post(
        "/api/v1/predict",
        json={
            "symptoms": "itching"
        },
        headers=headers
    )

    assert response.status_code == 400


def test_prediction_rejects_unknown_symptom_field(client):

    headers = get_auth_headers(client)

    response = client.post(
        "/api/v1/predict",
        json={
            "symptoms": {
                "Symptom_1": "itching",
                "Symptom_99": "unknown"
            }
        },
        headers=headers
    )

    assert response.status_code == 400

    assert "Symptom_99" in (
        response.get_json()["fields"]
    )


def test_prediction_rejects_non_string_symptom(client):

    headers = get_auth_headers(client)

    response = client.post(
        "/api/v1/predict",
        json={
            "symptoms": {
                "Symptom_1": 123
            }
        },
        headers=headers
    )

    assert response.status_code == 400


def test_prediction_rejects_long_symptom(client):

    headers = get_auth_headers(client)

    response = client.post(
        "/api/v1/predict",
        json={
            "symptoms": {
                "Symptom_1": "x" * 101
            }
        },
        headers=headers
    )

    assert response.status_code == 400
    assert "too long" in (
        response.get_json()["error"]
    )


def test_prediction_rejects_empty_symptoms(client):

    headers = get_auth_headers(client)

    response = client.post(
        "/api/v1/predict",
        json={
            "symptoms": {
                "Symptom_1": "  ",
                "Symptom_2": None
            }
        },
        headers=headers
    )

    assert response.status_code == 400


def test_prediction_model_unavailable(
    client, monkeypatch
):

    headers = get_auth_headers(client)

    def fake_predictor(symptoms):
        raise FileNotFoundError("Model file missing")

    monkeypatch.setattr(
        "app.api_v1.prediction.predict_disease",
        fake_predictor
    )

    response = client.post(
        "/api/v1/predict",
        json={"symptoms": VALID_SYMPTOMS},
        headers=headers
    )

    assert response.status_code == 503

    assert response.get_json()["error"] == (
        "The prediction model is unavailable."
    )


def test_prediction_internal_error(
    client, monkeypatch
):

    headers = get_auth_headers(client)

    def fake_predictor(symptoms):
        raise RuntimeError("Simulated prediction failure")

    monkeypatch.setattr(
        "app.api_v1.prediction.predict_disease",
        fake_predictor
    )

    response = client.post(
        "/api/v1/predict",
        json={"symptoms": VALID_SYMPTOMS},
        headers=headers
    )

    assert response.status_code == 500

    assert response.get_json()["error"] == (
        "Prediction failed. Please try again."
    )
