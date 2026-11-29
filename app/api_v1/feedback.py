from app.services.analytics_service import (
    invalidate_user_analytics_cache
)

from flask import jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.api_v1 import api_v1_bp
from app.extensions import db
from app.models import User, PredictionHistory, PredictionFeedback


# ============================================================
# POST: Submit prediction feedback
# ============================================================

@api_v1_bp.post("/feedback/<int:prediction_id>")
@jwt_required()
def submit_prediction_feedback(prediction_id):

    # --------------------------------------------------------
    # 1. Identify authenticated user using JWT
    # --------------------------------------------------------

    identity = get_jwt_identity()

    try:
        user_id = int(identity)

    except (TypeError, ValueError):
        return jsonify({
            "success": False,
            "error": "Invalid user identity in authentication token."
        }), 401

    try:
        user = db.session.get(User, user_id)

        if user is None or not user.is_active:
            return jsonify({
                "success": False,
                "error": "User account not found or inactive."
            }), 401

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to verify user for feedback submission."
        )

        return jsonify({
            "success": False,
            "error": "Unable to verify authenticated user."
        }), 500

    # --------------------------------------------------------
    # 2. Validate request content type
    # --------------------------------------------------------

    if not request.is_json:
        return jsonify({
            "success": False,
            "error": "Content-Type must be application/json."
        }), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "error": "Request body must be a JSON object."
        }), 400

    # --------------------------------------------------------
    # 3. Validate request fields
    # --------------------------------------------------------

    allowed_fields = {"rating", "comments"}

    unknown_fields = set(data) - allowed_fields

    if unknown_fields:
        return jsonify({
            "success": False,
            "error": "Unknown feedback field(s).",
            "fields": sorted(unknown_fields)
        }), 400

    if "rating" not in data:
        return jsonify({
            "success": False,
            "error": "Rating is required."
        }), 400

    rating = data["rating"]

    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(rating, bool) or not isinstance(rating, int):
        return jsonify({
            "success": False,
            "error": "Rating must be an integer between 1 and 5."
        }), 400

    if rating < 1 or rating > 5:
        return jsonify({
            "success": False,
            "error": "Rating must be between 1 and 5."
        }), 400

    # --------------------------------------------------------
    # 4. Validate optional comments
    # --------------------------------------------------------

    comments = data.get("comments")

    if comments is not None:

        if not isinstance(comments, str):
            return jsonify({
                "success": False,
                "error": "Comments must be a string or null."
            }), 400

        comments = comments.strip()

        if len(comments) > 2000:
            return jsonify({
                "success": False,
                "error": "Comments cannot exceed 2000 characters."
            }), 400

        if not comments:
            comments = None

    # --------------------------------------------------------
    # 5. Verify prediction ownership
    # --------------------------------------------------------

    try:

        prediction = db.session.scalar(
            select(PredictionHistory).where(
                PredictionHistory.id == prediction_id,
                PredictionHistory.user_id == user.id
            )
        )

        if prediction is None:
            return jsonify({
                "success": False,
                "error": "Prediction record not found."
            }), 404

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to verify prediction ownership."
        )

        return jsonify({
            "success": False,
            "error": "Unable to verify prediction record."
        }), 500

    # --------------------------------------------------------
    # 6. Create and save feedback
    # --------------------------------------------------------

    try:

        feedback = PredictionFeedback(
            user_id=user.id,
            prediction_id=prediction.id,
            rating=rating,
            comments=comments
        )

        db.session.add(feedback)
        db.session.commit()

        # Clear cached analytics after saving new feedback.
        invalidate_user_analytics_cache(user.id)

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to save prediction feedback."
        )

        return jsonify({
            "success": False,
            "error": "Unable to save feedback. Please try again."
        }), 500

    # --------------------------------------------------------
    # 7. Return successful response
    # --------------------------------------------------------

    return jsonify({

        "success": True,

        "message": "Feedback submitted successfully.",

        "feedback": {
            "id": feedback.id,
            "prediction_id": feedback.prediction_id,
            "rating": feedback.rating,
            "comments": feedback.comments,
            "created_at": (
                feedback.created_at.isoformat()
                if feedback.created_at else None
            )
        }

    }), 201
