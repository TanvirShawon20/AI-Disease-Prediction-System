from flask import jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import SQLAlchemyError

from app.api_v1 import api_v1_bp
from app.extensions import db
from app.models import User

from app.services.analytics_service import (
    get_analytics_summary,
    get_prediction_trends,
    get_model_analytics
)


# ============================================================
# Helper: Get authenticated active user
# ============================================================

def get_analytics_user():

    identity = get_jwt_identity()

    try:
        user_id = int(identity)

    except (TypeError, ValueError):
        return None

    user = db.session.get(User, user_id)

    if user is None or not user.is_active:
        return None

    return user


# ============================================================
# GET: Analytics summary
# ============================================================

@api_v1_bp.get("/analytics/summary")
@jwt_required()
def analytics_summary():

    try:

        user = get_analytics_user()

        if user is None:
            return jsonify({
                "success": False,
                "error": "User account not found or inactive."
            }), 401

        summary = get_analytics_summary(user.id)

        return jsonify({
            "success": True,
            "summary": summary
        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to calculate analytics summary."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve analytics summary."
        }), 500


# ============================================================
# GET: Prediction trends
# ============================================================

@api_v1_bp.get("/analytics/trends")
@jwt_required()
def analytics_trends():

    # --------------------------------------------------------
    # 1. Validate days parameter
    # --------------------------------------------------------

    days_raw = request.args.get("days", "30")

    try:
        days = int(days_raw)

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "error": "days must be an integer."
        }), 400

    if days not in (7, 30, 90):
        return jsonify({
            "success": False,
            "error": "days must be 7, 30, or 90."
        }), 400

    # --------------------------------------------------------
    # 2. Calculate trends for authenticated user
    # --------------------------------------------------------

    try:

        user = get_analytics_user()

        if user is None:
            return jsonify({
                "success": False,
                "error": "User account not found or inactive."
            }), 401

        trends = get_prediction_trends(
            user.id,
            days=days
        )

        return jsonify({
            "success": True,
            "trends": trends
        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to calculate prediction trends."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve prediction trends."
        }), 500


# ============================================================
# GET: Model analytics
# ============================================================

@api_v1_bp.get("/analytics/models")
@jwt_required()
def analytics_models():

    try:

        user = get_analytics_user()

        if user is None:
            return jsonify({
                "success": False,
                "error": "User account not found or inactive."
            }), 401

        model_info = get_model_analytics(user.id)

        return jsonify({
            "success": True,
            "model": model_info
        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to retrieve model analytics."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve model information."
        }), 500
