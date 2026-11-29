from app.extensions import db
from app.models import User, PredictionHistory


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


def create_prediction(user_id):

    record = PredictionHistory(
        user_id=user_id,
        predicted_disease="Fungal infection",
        confidence=0.91,
        top_3_predictions=[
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
                "disease": "Malaria",
                "probability": 0.03
            }
        ],
        symptoms={
            "Symptom_1": "itching",
            "Symptom_2": "skin_rash",
            "Symptom_3": "nodal_skin_eruptions"
        },
        model_version="test-model"
    )

    db.session.add(record)
    db.session.commit()

    return record


# ============================================================
# TEST 1: Successful PDF generation
# ============================================================

def test_download_prediction_report_success(client):

    headers, user = create_authenticated_user(
        client,
        "pdfuser",
        "pdfuser@example.com"
    )

    record = create_prediction(user.id)

    response = client.get(
        f"/api/v1/report/{record.id}/pdf",
        headers=headers
    )

    assert response.status_code == 200

    assert response.mimetype == "application/pdf"

    assert response.data.startswith(b"%PDF-")

    assert "attachment" in (
        response.headers.get("Content-Disposition", "")
    )

    assert (
        f"prediction-report-{record.id}.pdf"
        in response.headers["Content-Disposition"]
    )

    assert response.headers["Cache-Control"] == "no-store"


# ============================================================
# TEST 2: PDF endpoint requires JWT
# ============================================================

def test_download_report_requires_jwt(client):

    response = client.get(
        "/api/v1/report/1/pdf"
    )

    assert response.status_code == 401


# ============================================================
# TEST 3: Nonexistent prediction returns 404
# ============================================================

def test_download_report_not_found(client):

    headers, user = create_authenticated_user(
        client,
        "pdfnotfound",
        "pdfnotfound@example.com"
    )

    response = client.get(
        "/api/v1/report/99999/pdf",
        headers=headers
    )

    assert response.status_code == 404

    assert response.get_json()["error"] == (
        "Prediction record not found."
    )


# ============================================================
# TEST 4: Prevent access to another user's PDF
# ============================================================

def test_user_cannot_download_other_users_report(client):

    headers_a, user_a = create_authenticated_user(
        client,
        "pdfowner",
        "pdfowner@example.com"
    )

    headers_b, user_b = create_authenticated_user(
        client,
        "pdfother",
        "pdfother@example.com"
    )

    record = create_prediction(user_a.id)

    response = client.get(
        f"/api/v1/report/{record.id}/pdf",
        headers=headers_b
    )

    assert response.status_code == 404

    assert response.get_json()["error"] == (
        "Prediction record not found."
    )


# ============================================================
# TEST 5: Different users can download their own reports
# ============================================================

def test_users_can_download_their_own_reports(client):

    headers_a, user_a = create_authenticated_user(
        client,
        "pdfusera",
        "pdfusera@example.com"
    )

    headers_b, user_b = create_authenticated_user(
        client,
        "pdfuserb",
        "pdfuserb@example.com"
    )

    record_a = create_prediction(user_a.id)
    record_b = create_prediction(user_b.id)

    response_a = client.get(
        f"/api/v1/report/{record_a.id}/pdf",
        headers=headers_a
    )

    response_b = client.get(
        f"/api/v1/report/{record_b.id}/pdf",
        headers=headers_b
    )

    assert response_a.status_code == 200
    assert response_b.status_code == 200

    assert response_a.data.startswith(b"%PDF-")
    assert response_b.data.startswith(b"%PDF-")
