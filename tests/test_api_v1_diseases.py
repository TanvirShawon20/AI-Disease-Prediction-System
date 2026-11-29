from datetime import datetime, timezone

import pytest

from app.extensions import db
from app.models import DiseaseInfo


def create_disease(name, description=None, precautions=None):
    """Create a disease information record for testing."""

    disease = DiseaseInfo(
        name=name,
        description=description,
        precautions=precautions,
        source="Test source",
        updated_at=datetime.now(timezone.utc)
    )

    db.session.add(disease)
    db.session.commit()

    return disease


# ============================================================
# TEST 1: List diseases with pagination
# ============================================================

def test_get_diseases_with_pagination(client):

    create_disease("Fungal infection", "A test description.")
    create_disease("Malaria", "A mosquito-borne disease.")
    create_disease("Allergy", "A test allergy description.")

    response = client.get(
        "/api/v1/diseases?page=1&per_page=2"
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

    # Results should be ordered alphabetically.
    assert data["items"][0]["name"] == "Allergy"
    assert data["items"][1]["name"] == "Fungal infection"


# ============================================================
# TEST 2: Retrieve second page
# ============================================================

def test_get_diseases_second_page(client):

    create_disease("Disease A")
    create_disease("Disease B")
    create_disease("Disease C")

    response = client.get(
        "/api/v1/diseases?page=2&per_page=2"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert len(data["items"]) == 1
    assert data["pagination"]["page"] == 2
    assert data["pagination"]["has_prev"] is True
    assert data["pagination"]["has_next"] is False


# ============================================================
# TEST 3: Reject invalid list pagination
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
def test_get_diseases_rejects_invalid_pagination(client, query):

    response = client.get(
        f"/api/v1/diseases{query}"
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False


# ============================================================
# TEST 4: Search by disease name
# ============================================================

def test_search_diseases_by_name(client):

    create_disease(
        "Fungal Infection",
        "A test disease description."
    )

    create_disease(
        "Malaria",
        "A mosquito-borne disease."
    )

    response = client.get(
        "/api/v1/diseases/search?q=fungal"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["success"] is True
    assert data["query"] == "fungal"
    assert len(data["items"]) == 1

    assert data["items"][0]["name"] == "Fungal Infection"


# ============================================================
# TEST 5: Search by disease description
# ============================================================

def test_search_diseases_by_description(client):

    create_disease(
        "Malaria",
        "A disease transmitted through mosquitoes."
    )

    create_disease(
        "Allergy",
        "A different test description."
    )

    response = client.get(
        "/api/v1/diseases/search?q=mosquitoes"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert len(data["items"]) == 1
    assert data["items"][0]["name"] == "Malaria"


# ============================================================
# TEST 6: Search is case-insensitive
# ============================================================

def test_search_diseases_case_insensitive(client):

    create_disease(
        "Fungal Infection",
        "Example description."
    )

    response = client.get(
        "/api/v1/diseases/search?q=FUNGAL"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert len(data["items"]) == 1
    assert data["items"][0]["name"] == "Fungal Infection"


# ============================================================
# TEST 7: Reject missing search query
# ============================================================

def test_search_diseases_requires_query(client):

    response = client.get(
        "/api/v1/diseases/search"
    )

    assert response.status_code == 400

    assert response.get_json()["error"] == (
        "Search query parameter 'q' is required."
    )


# ============================================================
# TEST 8: Reject search query exceeding 120 characters
# ============================================================

def test_search_diseases_rejects_long_query(client):

    long_query = "a" * 121

    response = client.get(
        "/api/v1/diseases/search",
        query_string={"q": long_query}
    )

    assert response.status_code == 400

    assert "120" in response.get_json()["error"]


# ============================================================
# TEST 9: Reject invalid search pagination
# ============================================================

def test_search_diseases_rejects_invalid_pagination(client):

    response = client.get(
        "/api/v1/diseases/search?q=fungal&page=abc"
    )

    assert response.status_code == 400


# ============================================================
# TEST 10: Retrieve individual disease information
# ============================================================

def test_get_disease_detail_success(client):

    disease = create_disease(
        name="Fungal Infection",
        description="Example disease description.",
        precautions=[
            "Maintain personal hygiene.",
            "Keep affected areas clean and dry."
        ]
    )

    response = client.get(
        f"/api/v1/diseases/{disease.id}"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["success"] is True

    item = data["item"]

    assert item["id"] == disease.id
    assert item["name"] == "Fungal Infection"

    assert item["description"] == (
        "Example disease description."
    )

    assert len(item["precautions"]) == 2
    assert item["source"] == "Test source"
    assert item["updated_at"] is not None


# ============================================================
# TEST 11: Return 404 for nonexistent disease
# ============================================================

def test_get_disease_detail_not_found(client):

    response = client.get(
        "/api/v1/diseases/99999"
    )

    assert response.status_code == 404

    assert response.get_json()["error"] == (
        "Disease information not found."
    )


# ============================================================
# TEST 12: Empty disease database
# ============================================================

def test_get_diseases_empty_database(client):

    response = client.get(
        "/api/v1/diseases"
    )

    assert response.status_code == 200

    data = response.get_json()

    assert data["success"] is True
    assert data["items"] == []
    assert data["pagination"]["total"] == 0
    assert data["pagination"]["pages"] == 0
    assert data["pagination"]["has_next"] is False


# ============================================================
# TEST 13: Disease information endpoints are public
# ============================================================

def test_disease_endpoints_do_not_require_jwt(client):

    disease = create_disease(
        "Fungal Infection",
        "Example description."
    )

    list_response = client.get("/api/v1/diseases")

    search_response = client.get(
        "/api/v1/diseases/search?q=fungal"
    )

    detail_response = client.get(
        f"/api/v1/diseases/{disease.id}"
    )

    assert list_response.status_code == 200
    assert search_response.status_code == 200
    assert detail_response.status_code == 200
