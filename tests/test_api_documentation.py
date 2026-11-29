
def test_swagger_ui_is_available(client):

    response = client.get("/api/docs")

    assert response.status_code == 200
    assert "text/html" in response.content_type


def test_swagger_json_is_available(client):

    response = client.get("/api/swagger.json")

    assert response.status_code == 200

    data = response.get_json()

    assert data["swagger"] == "2.0"
    assert data["info"]["title"] == (
        "AI Disease Prediction System API"
    )


def test_swagger_documents_all_versioned_endpoints(client):

    response = client.get("/api/swagger.json")

    schema = response.get_json()

    expected_paths = [
        "/v1/auth/register",
        "/v1/auth/login",
        "/v1/auth/me",
        "/v1/predict",
        "/v1/history",
        "/v1/history/{prediction_id}",
        "/v1/feedback/{prediction_id}",
        "/v1/diseases",
        "/v1/diseases/search",
        "/v1/diseases/{disease_id}",
        "/v1/analytics/summary",
        "/v1/analytics/trends",
        "/v1/analytics/models",
        "/v1/report/{prediction_id}/pdf"
    ]

    for path in expected_paths:
        assert path in schema["paths"]


def test_swagger_documents_jwt_authorization(client):

    response = client.get("/api/swagger.json")

    schema = response.get_json()

    assert "BearerAuth" in schema["securityDefinitions"]

    assert schema["paths"]["/v1/predict"]["post"]["security"] == [
        {"BearerAuth": []}
    ]


def test_public_disease_endpoint_has_no_jwt_requirement(client):

    response = client.get("/api/swagger.json")

    schema = response.get_json()

    operation = schema["paths"]["/v1/diseases"]["get"]

    assert "security" not in operation


def test_swagger_documents_pdf_response(client):

    response = client.get("/api/swagger.json")

    schema = response.get_json()

    operation = schema["paths"][
        "/v1/report/{prediction_id}/pdf"
    ]["get"]

    assert "application/pdf" in operation["produces"]

    assert operation["responses"]["200"]["schema"]["type"] == "file"
