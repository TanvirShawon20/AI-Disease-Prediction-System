def json_response(description, model=None):

    response = {
        "description": description
    }

    if model:
        response["schema"] = {
            "$ref": f"#/definitions/{model}"
        }

    return response


def error_response(description):
    return json_response(description, "ErrorResponse")


def body_parameter(model, description="JSON request body"):

    return {
        "name": "body",
        "in": "body",
        "required": True,
        "description": description,
        "schema": {
            "$ref": f"#/definitions/{model}"
        }
    }


def query_parameter(name, description, default=None, minimum=None, maximum=None):

    parameter = {
        "name": name,
        "in": "query",
        "type": "integer",
        "required": False,
        "description": description
    }

    if default is not None:
        parameter["default"] = default

    if minimum is not None:
        parameter["minimum"] = minimum

    if maximum is not None:
        parameter["maximum"] = maximum

    return parameter


def path_parameter(name, description):

    return {
        "name": name,
        "in": "path",
        "type": "integer",
        "required": True,
        "description": description
    }


def operation(
    tag,
    summary,
    description,
    responses,
    parameters=None,
    protected=False,
    produces=None
):

    result = {
        "tags": [tag],
        "summary": summary,
        "description": description,
        "responses": responses
    }

    if parameters:
        result["parameters"] = parameters

    if protected:
        result["security"] = [
            {"BearerAuth": []}
        ]

    if produces:
        result["produces"] = produces

    return result


# ============================================================
# SWAGGER / OPENAPI DATA MODELS
# ============================================================

SYMTOM_PROPERTIES = {
    f"Symptom_{i}": {
        "type": "string",
        "maxLength": 100,
        "description": f"Symptom input field {i}. Optional."
    }
    for i in range(1, 18)
}


DEFINITIONS = {

    "ErrorResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "message": {"type": "string"},
            "error": {"type": "string"},
            "fields": {
                "type": "array",
                "items": {"type": "string"}
            }
        }
    },

    "User": {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "username": {"type": "string"},
            "email": {"type": "string", "format": "email"}
        }
    },

    "RegisterRequest": {
        "type": "object",
        "required": ["username", "email", "password"],
        "properties": {
            "username": {
                "type": "string",
                "minLength": 3,
                "maxLength": 80
            },
            "email": {
                "type": "string",
                "format": "email",
                "maxLength": 255
            },
            "password": {
                "type": "string",
                "minLength": 8,
                "maxLength": 128
            }
        }
    },

    "LoginRequest": {
        "type": "object",
        "required": ["email", "password"],
        "properties": {
            "email": {
                "type": "string",
                "format": "email"
            },
            "password": {
                "type": "string"
            }
        }
    },

    "RegisterResponse": {
        "type": "object",
        "properties": {
            "message": {"type": "string"},
            "user": {"$ref": "#/definitions/User"}
        }
    },

    "LoginResponse": {
        "type": "object",
        "properties": {
            "access_token": {"type": "string"},
            "token_type": {
                "type": "string",
                "example": "Bearer"
            },
            "expires_in_seconds": {"type": "integer"},
            "user": {"$ref": "#/definitions/User"}
        }
    },

    "MeResponse": {
        "type": "object",
        "properties": {
            "user": {"$ref": "#/definitions/User"}
        }
    },

    "PredictionRequest": {
        "type": "object",
        "required": ["symptoms"],
        "properties": {
            "symptoms": {
                "type": "object",
                "description": (
                    "Provide at least one non-empty symptom. "
                    "Only Symptom_1 through Symptom_17 are supported."
                ),
                "minProperties": 1,
                "additionalProperties": False,
                "properties": SYMTOM_PROPERTIES
            }
        }
    },

    "TopPrediction": {
        "type": "object",
        "properties": {
            "rank": {"type": "integer"},
            "disease": {"type": "string"},
            "probability": {
                "type": "number",
                "format": "float"
            }
        }
    },

    "PredictionResult": {
        "type": "object",
        "properties": {
            "disease": {"type": "string"},
            "confidence": {"type": "number"},
            "is_confident": {"type": "boolean"},
            "threshold": {"type": "number"},
            "top_3": {
                "type": "array",
                "items": {"$ref": "#/definitions/TopPrediction"}
            }
        }
    },

    "PredictionResponse": {
        "type": "object",
        "properties": {
            "message": {"type": "string"},
            "prediction_id": {"type": "integer"},
            "prediction": {
                "$ref": "#/definitions/PredictionResult"
            },
            "disclaimer": {"type": "string"}
        }
    },

    "Pagination": {
        "type": "object",
        "properties": {
            "page": {"type": "integer"},
            "per_page": {"type": "integer"},
            "total": {"type": "integer"},
            "pages": {"type": "integer"},
            "has_next": {"type": "boolean"},
            "has_prev": {"type": "boolean"}
        }
    },

    "HistoryItem": {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "predicted_disease": {"type": "string"},
            "confidence": {"type": "number"},
            "top_3_predictions": {
                "type": "array",
                "items": {"$ref": "#/definitions/TopPrediction"}
            },
            "symptoms": {"type": "object"},
            "model_version": {"type": "string", "x-nullable": True},
            "created_at": {"type": "string", "format": "date-time"}
        }
    },

    "HistoryListResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "items": {
                "type": "array",
                "items": {"$ref": "#/definitions/HistoryItem"}
            },
            "pagination": {"$ref": "#/definitions/Pagination"}
        }
    },

    "HistoryDetailResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "item": {"$ref": "#/definitions/HistoryItem"}
        }
    },

    "FeedbackRequest": {
        "type": "object",
        "required": ["rating"],
        "additionalProperties": False,
        "properties": {
            "rating": {
                "type": "integer",
                "minimum": 1,
                "maximum": 5
            },
            "comments": {
                "type": "string",
                "maxLength": 2000,
                "x-nullable": True
            }
        }
    },

    "FeedbackRecord": {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "prediction_id": {"type": "integer"},
            "rating": {"type": "integer"},
            "comments": {"type": "string", "x-nullable": True},
            "created_at": {"type": "string", "format": "date-time"}
        }
    },

    "FeedbackResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "message": {"type": "string"},
            "feedback": {"$ref": "#/definitions/FeedbackRecord"}
        }
    },

    "Disease": {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "name": {"type": "string"},
            "description": {"type": "string", "x-nullable": True},
            "precautions": {
                "type": "array",
                "items": {"type": "string"},
                "x-nullable": True
            },
            "source": {"type": "string", "x-nullable": True},
            "updated_at": {
                "type": "string",
                "format": "date-time",
                "x-nullable": True
            }
        }
    },

    "DiseaseListResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "items": {
                "type": "array",
                "items": {"$ref": "#/definitions/Disease"}
            },
            "pagination": {"$ref": "#/definitions/Pagination"}
        }
    },

    "DiseaseDetailResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "item": {"$ref": "#/definitions/Disease"}
        }
    },

    "TopDisease": {
        "type": "object",
        "properties": {
            "disease": {"type": "string"},
            "count": {"type": "integer"}
        }
    },

    "AnalyticsSummary": {
        "type": "object",
        "properties": {
            "total_predictions": {"type": "integer"},
            "average_confidence": {"type": "number", "x-nullable": True},
            "top_diseases": {
                "type": "array",
                "items": {"$ref": "#/definitions/TopDisease"}
            },
            "total_feedback": {"type": "integer"},
            "average_rating": {"type": "number", "x-nullable": True}
        }
    },

    "AnalyticsSummaryResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "summary": {"$ref": "#/definitions/AnalyticsSummary"}
        }
    },

    "TrendItem": {
        "type": "object",
        "properties": {
            "date": {"type": "string", "format": "date"},
            "prediction_count": {"type": "integer"},
            "average_confidence": {"type": "number", "x-nullable": True}
        }
    },

    "TrendsResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "trends": {
                "type": "object",
                "properties": {
                    "days": {"type": "integer"},
                    "start_date": {"type": "string", "format": "date"},
                    "end_date": {"type": "string", "format": "date"},
                    "total_predictions": {"type": "integer"},
                    "items": {
                        "type": "array",
                        "items": {"$ref": "#/definitions/TrendItem"}
                    }
                }
            }
        }
    },

    "ModelAnalytics": {
        "type": "object",
        "properties": {
            "available": {"type": "boolean"},
            "artifact": {"type": "string"},
            "confidence_threshold": {"type": "number"},
            "number_of_classes": {"type": "integer", "x-nullable": True},
            "pipeline_type": {"type": "string", "x-nullable": True},
            "estimator_type": {"type": "string", "x-nullable": True},
            "recorded_model_versions": {
                "type": "array",
                "items": {"type": "string"}
            },
            "message": {"type": "string", "x-nullable": True}
        }
    },

    "ModelAnalyticsResponse": {
        "type": "object",
        "properties": {
            "success": {"type": "boolean"},
            "model": {"$ref": "#/definitions/ModelAnalytics"}
        }
    }
}


# ============================================================
# SWAGGER SPECIFICATION
# ============================================================

SWAGGER_SPEC = {

    "swagger": "2.0",

    "info": {
        "title": "AI Disease Prediction System API",
        "version": "1.0.0",
        "description": (
            "REST API for the AI Disease Prediction System. "
            "Includes JWT authentication, disease prediction, "
            "prediction history, feedback, disease information, "
            "analytics and PDF reports."
        )
    },

    "basePath": "/api",

    "consumes": ["application/json"],

    "produces": ["application/json"],

    "securityDefinitions": {
        "BearerAuth": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": (
                "JWT Bearer authentication. Enter the complete "
                "value: Bearer YOUR_ACCESS_TOKEN"
            )
        }
    },

    "tags": [
        {"name": "Status", "description": "API status"},
        {"name": "Authentication", "description": "JWT authentication"},
        {"name": "Prediction", "description": "Disease prediction"},
        {"name": "History", "description": "User prediction history"},
        {"name": "Feedback", "description": "Prediction feedback"},
        {"name": "Diseases", "description": "Disease information"},
        {"name": "Analytics", "description": "User analytics"},
        {"name": "Reports", "description": "PDF prediction reports"}
    ],

    "paths": {

        # ----------------------------------------------------
        # Legacy API routes
        # ----------------------------------------------------

        "/status": {
            "get": operation(
                "Status",
                "Check API status",
                "Public endpoint for checking API availability.",
                {
                    "200": json_response("API is available."),
                }
            )
        },

        "/predict": {
            "post": operation(
                "Prediction",
                "Legacy disease prediction",
                (
                    "Legacy Flask-Login session-based endpoint. "
                    "For token authentication, use POST /v1/predict."
                ),
                {
                    "200": json_response("Prediction completed."),
                    "400": error_response("Invalid symptom input."),
                    "401": error_response("Login required."),
                    "415": error_response("JSON required."),
                    "503": error_response("Model unavailable."),
                    "500": error_response("Prediction failed.")
                },
                parameters=[
                    body_parameter("PredictionRequest")
                ]
            )
        },

        "/history": {
            "get": operation(
                "History",
                "Legacy prediction history",
                (
                    "Legacy Flask-Login session-based history endpoint. "
                    "For JWT authentication, use GET /v1/history."
                ),
                {
                    "200": json_response("History retrieved."),
                    "400": error_response("Invalid pagination."),
                    "401": error_response("Login required."),
                    "500": error_response("History retrieval failed.")
                },
                parameters=[
                    query_parameter("page", "Page number.", 1, 1),
                    query_parameter("per_page", "Records per page.", 10, 1, 50)
                ]
            )
        },

        # ----------------------------------------------------
        # Authentication
        # ----------------------------------------------------

        "/v1/auth/register": {
            "post": operation(
                "Authentication",
                "Register a new user",
                "Creates a user account. Password is stored as a hash.",
                {
                    "201": json_response("Account created.", "RegisterResponse"),
                    "400": error_response("Invalid registration data."),
                    "409": error_response("Username or email already exists."),
                    "500": error_response("Registration failed.")
                },
                parameters=[
                    body_parameter("RegisterRequest")
                ]
            )
        },

        "/v1/auth/login": {
            "post": operation(
                "Authentication",
                "Log in and obtain JWT",
                "Authenticates a user and returns an access token.",
                {
                    "200": json_response("Login successful.", "LoginResponse"),
                    "400": error_response("Invalid request."),
                    "401": error_response("Invalid credentials or inactive account.")
                },
                parameters=[
                    body_parameter("LoginRequest")
                ]
            )
        },

        "/v1/auth/me": {
            "get": operation(
                "Authentication",
                "Get current authenticated user",
                "Returns the profile associated with the access token.",
                {
                    "200": json_response("User profile retrieved.", "MeResponse"),
                    "401": error_response("Invalid or missing token.")
                },
                protected=True
            )
        },

        # ----------------------------------------------------
        # JWT prediction
        # ----------------------------------------------------

        "/v1/predict": {
            "post": operation(
                "Prediction",
                "Predict disease from symptoms",
                (
                    "Submits symptoms to the trained ML model, "
                    "saves prediction history and returns the result."
                ),
                {
                    "200": json_response("Prediction completed.", "PredictionResponse"),
                    "400": error_response("Invalid symptoms."),
                    "401": error_response("JWT authentication required."),
                    "415": error_response("JSON required."),
                    "500": error_response("Prediction or database error."),
                    "503": error_response("Prediction model unavailable.")
                },
                parameters=[
                    body_parameter("PredictionRequest")
                ],
                protected=True
            )
        },

        # ----------------------------------------------------
        # Prediction history
        # ----------------------------------------------------

        "/v1/history": {
            "get": operation(
                "History",
                "List prediction history",
                "Returns paginated prediction records belonging to the authenticated user.",
                {
                    "200": json_response("History retrieved.", "HistoryListResponse"),
                    "400": error_response("Invalid pagination."),
                    "401": error_response("JWT authentication required."),
                    "500": error_response("Unable to retrieve history.")
                },
                parameters=[
                    query_parameter("page", "Page number.", 1, 1),
                    query_parameter("per_page", "Records per page.", 10, 1, 50)
                ],
                protected=True
            )
        },

        "/v1/history/{prediction_id}": {
            "get": operation(
                "History",
                "Get a prediction record",
                "Returns one prediction belonging to the authenticated user.",
                {
                    "200": json_response("Prediction retrieved.", "HistoryDetailResponse"),
                    "401": error_response("JWT authentication required."),
                    "404": error_response("Prediction not found."),
                    "500": error_response("Unable to retrieve prediction.")
                },
                parameters=[
                    path_parameter("prediction_id", "Prediction record ID.")
                ],
                protected=True
            )
        },

        # ----------------------------------------------------
        # Feedback
        # ----------------------------------------------------

        "/v1/feedback/{prediction_id}": {
            "post": operation(
                "Feedback",
                "Submit prediction feedback",
                (
                    "Submits a rating between 1 and 5 for a prediction "
                    "belonging to the authenticated user."
                ),
                {
                    "201": json_response("Feedback created.", "FeedbackResponse"),
                    "400": error_response("Invalid feedback."),
                    "401": error_response("JWT authentication required."),
                    "404": error_response("Prediction not found."),
                    "415": error_response("JSON required."),
                    "500": error_response("Unable to save feedback.")
                },
                parameters=[
                    path_parameter("prediction_id", "Prediction record ID."),
                    body_parameter("FeedbackRequest")
                ],
                protected=True
            )
        },

        # ----------------------------------------------------
        # Disease information
        # ----------------------------------------------------

        "/v1/diseases": {
            "get": operation(
                "Diseases",
                "List diseases",
                "Public, paginated disease information catalogue.",
                {
                    "200": json_response("Diseases retrieved.", "DiseaseListResponse"),
                    "400": error_response("Invalid pagination."),
                    "500": error_response("Unable to retrieve diseases.")
                },
                parameters=[
                    query_parameter("page", "Page number.", 1, 1),
                    query_parameter("per_page", "Records per page.", 10, 1, 50)
                ]
            )
        },

        "/v1/diseases/search": {
            "get": operation(
                "Diseases",
                "Search diseases",
                "Public case-insensitive search by disease name or description.",
                {
                    "200": json_response("Search completed.", "DiseaseListResponse"),
                    "400": error_response("Invalid or missing search query."),
                    "500": error_response("Search failed.")
                },
                parameters=[
                    {
                        "name": "q",
                        "in": "query",
                        "type": "string",
                        "required": True,
                        "description": "Search term. Maximum 120 characters."
                    },
                    query_parameter("page", "Page number.", 1, 1),
                    query_parameter("per_page", "Records per page.", 10, 1, 50)
                ]
            )
        },

        "/v1/diseases/{disease_id}": {
            "get": operation(
                "Diseases",
                "Get disease information",
                "Public retrieval of an individual disease record.",
                {
                    "200": json_response("Disease retrieved.", "DiseaseDetailResponse"),
                    "404": error_response("Disease not found."),
                    "500": error_response("Unable to retrieve disease.")
                },
                parameters=[
                    path_parameter("disease_id", "Disease record ID.")
                ]
            )
        },

        # ----------------------------------------------------
        # Analytics
        # ----------------------------------------------------

        "/v1/analytics/summary": {
            "get": operation(
                "Analytics",
                "Get analytics summary",
                "Returns prediction and feedback statistics for the authenticated user.",
                {
                    "200": json_response("Analytics calculated.", "AnalyticsSummaryResponse"),
                    "401": error_response("JWT authentication required."),
                    "500": error_response("Analytics calculation failed.")
                },
                protected=True
            )
        },

        "/v1/analytics/trends": {
            "get": operation(
                "Analytics",
                "Get prediction trends",
                "Returns daily prediction counts and average confidence.",
                {
                    "200": json_response("Trends calculated.", "TrendsResponse"),
                    "400": error_response("Invalid days parameter."),
                    "401": error_response("JWT authentication required."),
                    "500": error_response("Trend calculation failed.")
                },
                parameters=[
                    {
                        "name": "days",
                        "in": "query",
                        "type": "integer",
                        "required": False,
                        "default": 30,
                        "enum": [7, 30, 90],
                        "description": "Number of days."
                    }
                ],
                protected=True
            )
        },

        "/v1/analytics/models": {
            "get": operation(
                "Analytics",
                "Get model information",
                "Returns trained model availability and model metadata.",
                {
                    "200": json_response("Model information retrieved.", "ModelAnalyticsResponse"),
                    "401": error_response("JWT authentication required."),
                    "500": error_response("Unable to retrieve model information.")
                },
                protected=True
            )
        },

        # ----------------------------------------------------
        # PDF reports
        # ----------------------------------------------------

        "/v1/report/{prediction_id}/pdf": {
            "get": operation(
                "Reports",
                "Download prediction PDF report",
                (
                    "Generates a PDF report for a prediction belonging "
                    "to the authenticated user."
                ),
                {
                    "200": {
                        "description": "Generated PDF report.",
                        "schema": {"type": "file"}
                    },
                    "401": error_response("JWT authentication required."),
                    "404": error_response("Prediction not found."),
                    "500": error_response("PDF generation failed.")
                },
                parameters=[
                    path_parameter("prediction_id", "Prediction record ID.")
                ],
                protected=True,
                produces=["application/pdf"]
            )
        }

    },

    "definitions": DEFINITIONS
}
