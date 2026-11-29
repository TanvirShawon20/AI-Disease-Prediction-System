from flask import jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import select, func
from sqlalchemy.exc import SQLAlchemyError

from app.api_v1 import api_v1_bp
from app.extensions import db
from app.models import User, PredictionHistory

# Helper: Get authenticated user

def get_authenticated_user():

    identity = get_jwt_identity()

    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None

    return db.session.get(User, user_id)


# Helper: Serialize prediction history

def serialize_prediction(record):

    return {
        "id": record.id,
        "predicted_disease": record.predicted_disease,
        "confidence": record.confidence,
        "top_3_predictions": record.top_3_predictions,
        "symptoms": record.symptoms,
        "model_version": record.model_version,
        "created_at": (
            record.created_at.isoformat()
            if record.created_at else None
        )
    }


# GET: Prediction history with pagination

@api_v1_bp.get("/history")
@jwt_required()
def get_prediction_history():

    # 1. Validate pagination parameters

    page_raw = request.args.get("page", "1")
    per_page_raw = request.args.get("per_page", "10")

    try:
        page = int(page_raw)
        per_page = int(per_page_raw)

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "error": "page and per_page must be integers."
        }), 400

    if page < 1:
        return jsonify({
            "success": False,
            "error": "page must be a positive integer."
        }), 400

    if per_page < 1 or per_page > 50:
        return jsonify({
            "success": False,
            "error": "per_page must be between 1 and 50."
        }), 400

    # 2. Identify authenticated user

    try:
        user = get_authenticated_user()

        if user is None or not user.is_active:
            return jsonify({
                "success": False,
                "error": "User account not found or inactive."
            }), 401

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to verify user for prediction history."
        )

        return jsonify({
            "success": False,
            "error": "Unable to verify authenticated user."
        }), 500

    # 3. Retrieve user-specific prediction history

    try:

        base_query = select(PredictionHistory).where(
            PredictionHistory.user_id == user.id
        )

        total = db.session.scalar(
            select(func.count()).select_from(
                base_query.subquery()
            )
        )

        records = db.session.scalars(
            base_query.order_by(
                PredictionHistory.created_at.desc(),
                PredictionHistory.id.desc()
            )
            .offset((page - 1) * per_page)
            .limit(per_page)
        ).all()

        total_pages = (
            (total + per_page - 1) // per_page
        )

        return jsonify({

            "success": True,

            "items": [
                serialize_prediction(record)
                for record in records
            ],

            "pagination": {
                "page": page,
                "per_page": per_page,
                "total": total,
                "pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1 and total > 0
            }

        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to retrieve prediction history."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve prediction history."
        }), 500


# GET: Individual prediction history

@api_v1_bp.get("/history/<int:prediction_id>")
@jwt_required()
def get_prediction_detail(prediction_id):

    # 1. Identify authenticated user

    try:

        user = get_authenticated_user()

        if user is None or not user.is_active:
            return jsonify({
                "success": False,
                "error": "User account not found or inactive."
            }), 401

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to verify authenticated user."
        )

        return jsonify({
            "success": False,
            "error": "Unable to verify authenticated user."
        }), 500

    # 2. Retrieve prediction belonging to this user

    try:

        record = db.session.scalar(
            select(PredictionHistory).where(
                PredictionHistory.id == prediction_id,
                PredictionHistory.user_id == user.id
            )
        )

        if record is None:
            return jsonify({
                "success": False,
                "error": "Prediction record not found."
            }), 404

        # 3. Return individual prediction

        return jsonify({
            "success": True,
            "item": serialize_prediction(record)
        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to retrieve prediction details."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve prediction details."
        }), 500
