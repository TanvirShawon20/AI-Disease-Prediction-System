
from copy import deepcopy

from flask_restx import Api

from app.documentation.schemas import SWAGGER_SPEC


class ExistingRoutesDocumentationApi(Api):
    """
    Flask-RESTX Swagger UI for existing Flask routes.

    This class provides a custom Swagger specification
    without registering duplicate API route handlers.
    """

    def __init__(self, schema, *args, **kwargs):

        self._custom_schema = schema

        super().__init__(*args, **kwargs)

    @property
    def __schema__(self):
        return deepcopy(self._custom_schema)


def register_api_documentation(app):

    """
    Register Swagger UI and its JSON specification.

    Swagger UI:
        /api/docs

    Swagger JSON:
        /api/swagger.json
    """

    documentation_api = ExistingRoutesDocumentationApi(
        schema=SWAGGER_SPEC,
        app=app,

        version="1.0.0",

        title="AI Disease Prediction System API",

        description=(
            "Interactive API documentation for the "
            "AI Disease Prediction System."
        ),

        prefix="/api",

        doc="/api/docs",

        default_swagger_filename="swagger.json",

        authorizations=SWAGGER_SPEC["securityDefinitions"]
    )

    return documentation_api
