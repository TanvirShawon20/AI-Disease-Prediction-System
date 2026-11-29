
from flask import Blueprint

from app.extensions import csrf


api_v1_bp = Blueprint("api_v1", __name__)

csrf.exempt(api_v1_bp)


# Import route modules only after creating the blueprint.
from app.api_v1 import auth
from app.api_v1 import prediction
from app.api_v1 import history
from app.api_v1 import feedback
from app.api_v1 import diseases
from app.api_v1 import analytics
from app.api_v1 import reports
