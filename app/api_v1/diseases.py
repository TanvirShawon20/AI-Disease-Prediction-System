from flask import jsonify, request, current_app
from sqlalchemy import select, func, or_
from sqlalchemy.exc import SQLAlchemyError

from app.api_v1 import api_v1_bp
from app.extensions import db
from app.models import DiseaseInfo


# ============================================================
# Helper: Validate pagination parameters
# ============================================================

def get_pagination_parameters():

    page_raw = request.args.get("page", "1")
    per_page_raw = request.args.get("per_page", "10")

    try:
        page = int(page_raw)
        per_page = int(per_page_raw)

    except (TypeError, ValueError):
        return None, None, (
            "page and per_page must be integers."
        )

    if page < 1:
        return None, None, (
            "page must be a positive integer."
        )

    if per_page < 1 or per_page > 50:
        return None, None, (
            "per_page must be between 1 and 50."
        )

    return page, per_page, None


# ============================================================
# Helper: Serialize disease information
# ============================================================

def serialize_disease(disease):

    return {
        "id": disease.id,
        "name": disease.name,
        "description": disease.description,
        "precautions": disease.precautions,
        "source": disease.source,
        "updated_at": (
            disease.updated_at.isoformat()
            if disease.updated_at else None
        )
    }


# ============================================================
# Helper: Format pagination metadata
# ============================================================

def serialize_pagination(page, per_page, total):

    total_pages = (
        (total + per_page - 1) // per_page
    )

    return {
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1 and total > 0
    }


# ============================================================
# GET: List all diseases with pagination
# ============================================================

@api_v1_bp.get("/diseases")
def get_diseases():

    # 1. Validate pagination.
    page, per_page, error = get_pagination_parameters()

    if error:
        return jsonify({
            "success": False,
            "error": error
        }), 400

    # 2. Retrieve disease information.
    try:

        total = db.session.scalar(
            select(func.count()).select_from(DiseaseInfo)
        )

        records = db.session.scalars(
            select(DiseaseInfo)
            .order_by(
                func.lower(DiseaseInfo.name),
                DiseaseInfo.id
            )
            .offset((page - 1) * per_page)
            .limit(per_page)
        ).all()

        return jsonify({

            "success": True,

            "items": [
                serialize_disease(record)
                for record in records
            ],

            "pagination": serialize_pagination(
                page,
                per_page,
                total
            )

        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to retrieve disease information."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve disease information."
        }), 500


# ============================================================
# GET: Search diseases by name or description
# ============================================================

@api_v1_bp.get("/diseases/search")
def search_diseases():

    # 1. Validate search query.
    search_term = request.args.get("q", "").strip()

    if not search_term:
        return jsonify({
            "success": False,
            "error": "Search query parameter 'q' is required."
        }), 400

    if len(search_term) > 120:
        return jsonify({
            "success": False,
            "error": "Search query cannot exceed 120 characters."
        }), 400

    # 2. Validate pagination.
    page, per_page, error = get_pagination_parameters()

    if error:
        return jsonify({
            "success": False,
            "error": error
        }), 400

    # 3. Search disease names and descriptions.
    try:

        search_pattern = f"%{search_term.lower()}%"

        search_condition = or_(
            func.lower(DiseaseInfo.name).like(search_pattern),
            func.lower(
                func.coalesce(DiseaseInfo.description, "")
            ).like(search_pattern)
        )

        base_query = select(DiseaseInfo).where(
            search_condition
        )

        total = db.session.scalar(
            select(func.count()).select_from(
                base_query.subquery()
            )
        )

        records = db.session.scalars(
            base_query
            .order_by(
                func.lower(DiseaseInfo.name),
                DiseaseInfo.id
            )
            .offset((page - 1) * per_page)
            .limit(per_page)
        ).all()

        return jsonify({

            "success": True,

            "query": search_term,

            "items": [
                serialize_disease(record)
                for record in records
            ],

            "pagination": serialize_pagination(
                page,
                per_page,
                total
            )

        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Disease information search failed."
        )

        return jsonify({
            "success": False,
            "error": "Unable to search disease information."
        }), 500


# ============================================================
# GET: Retrieve individual disease information
# ============================================================

@api_v1_bp.get("/diseases/<int:disease_id>")
def get_disease_detail(disease_id):

    try:

        disease = db.session.get(
            DiseaseInfo,
            disease_id
        )

        if disease is None:
            return jsonify({
                "success": False,
                "error": "Disease information not found."
            }), 404

        return jsonify({
            "success": True,
            "item": serialize_disease(disease)
        }), 200

    except SQLAlchemyError:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to retrieve individual disease information."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve disease information."
        }), 500
