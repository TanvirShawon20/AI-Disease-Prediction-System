from app.services.analytics_service import (
    invalidate_user_analytics_cache
)

from flask import jsonify, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy.exc import SQLAlchemyError

from app.api_v1 import api_v1_bp
from app.extensions import db
from app.ml.predictor import predict_disease
from app.models import User, PredictionHistory


@api_v1_bp.post("/predict")
@jwt_required()
def predict():


    identity = get_jwt_identity()

    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return jsonify({
            "error": "Invalid user identity in authentication token."
        }), 401

    try:
        user = db.session.get(User, user_id)

        if user is None or not user.is_active:
            return jsonify({
                "error": "User account not found or inactive."
            }), 401

    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception(
            "Unable to retrieve authenticated user."
        )

        return jsonify({
            "error": "Unable to verify authenticated user."
        }), 500


    if not request.is_json:
        return jsonify({
            "error": "Content-Type must be application/json."
        }), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be a JSON object."
        }), 400


    symptoms = data.get("symptoms")

    if not isinstance(symptoms, dict):
        return jsonify({
            "error": "Provide symptoms as a JSON object."
        }), 400

    allowed_fields = {
        f"Symptom_{i}" for i in range(1, 18)
    }

    unknown_fields = set(symptoms) - allowed_fields

    if unknown_fields:
        return jsonify({
            "error": "Unknown symptom field(s).",
            "fields": sorted(unknown_fields)
        }), 400


    cleaned_symptoms = {}

    for field, value in symptoms.items():

        if value is None:
            continue

        if not isinstance(value, str):
            return jsonify({
                "error": f"{field} must be a string or null."
            }), 400

        value = value.strip()

        if value:

            if len(value) > 100:
                return jsonify({
                    "error": f"{field} is too long."
                }), 400

            cleaned_symptoms[field] = value

    if not cleaned_symptoms:
        return jsonify({
            "error": "Provide at least one non-empty symptom."
        }), 400


    try:

        result = predict_disease(cleaned_symptoms)

    except FileNotFoundError:

        current_app.logger.exception(
            "Disease prediction model file is missing."
        )

        return jsonify({
            "error": "The prediction model is unavailable."
        }), 503

    except Exception:

        current_app.logger.exception(
            "Disease prediction failed."
        )

        return jsonify({
            "error": "Prediction failed. Please try again."
        }), 500


    try:

        history = PredictionHistory(
            user_id=user.id,
            predicted_disease=result["disease"],
            confidence=result["confidence"],
            top_3_predictions=result["top_3"],
            symptoms=cleaned_symptoms,
            model_version=None
        )

        db.session.add(history)
        db.session.commit()

        # Clear cached analytics after saving a new prediction.
        invalidate_user_analytics_cache(user.id)

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to save prediction history."
        )

        return jsonify({
            "error": "Prediction completed, but saving history failed."
        }), 500


    return jsonify({

        "message": "Prediction completed successfully.",

        "prediction_id": history.id,

        "prediction": result,

        "disclaimer": (
            "Educational decision support only; "
            "this result is not a medical diagnosis."
        )

    }), 200
