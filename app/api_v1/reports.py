from flask import jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.api_v1 import api_v1_bp
from app.extensions import db
from app.models import User, PredictionHistory

from app.services.report_service import generate_prediction_pdf


# ============================================================
# GET: Download individual prediction PDF
# ============================================================

@api_v1_bp.get("/report/<int:prediction_id>/pdf")
@jwt_required()
def download_prediction_report(prediction_id):

    # --------------------------------------------------------
    # 1. Identify authenticated user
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
            "Unable to verify report user."
        )

        return jsonify({
            "success": False,
            "error": "Unable to verify authenticated user."
        }), 500

    # --------------------------------------------------------
    # 2. Retrieve prediction with ownership verification
    # --------------------------------------------------------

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

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to retrieve prediction for PDF report."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve prediction record."
        }), 500

    # --------------------------------------------------------
    # 3. Generate PDF
    # --------------------------------------------------------

    try:

        pdf_file = generate_prediction_pdf(record)

    except Exception:

        current_app.logger.exception(
            "Unable to generate prediction PDF report."
        )

        return jsonify({
            "success": False,
            "error": "Unable to generate PDF report."
        }), 500

    # --------------------------------------------------------
    # 4. Return downloadable PDF
    # --------------------------------------------------------

    response = send_file(
        pdf_file,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"prediction-report-{record.id}.pdf"
    )

    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"

    return response
