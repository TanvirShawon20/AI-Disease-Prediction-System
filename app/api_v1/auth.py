from flask import jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt_identity,
    jwt_required,
)
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.api_v1 import api_v1_bp
from app.extensions import db
from app.models import User


@api_v1_bp.post("/auth/register")
def api_register():
    if not request.is_json:
        return jsonify({
            "error": "Content-Type must be application/json."
        }), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be a JSON object."
        }), 400

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not all(isinstance(value, str) for value in (
        username, email, password
    )):
        return jsonify({
            "error": "Username, email, and password are required."
        }), 400

    username = username.strip()
    email = email.strip().lower()

    if not 3 <= len(username) <= 80:
        return jsonify({
            "error": "Username must contain 3 to 80 characters."
        }), 400

    if not all(
        character.isascii() and (
            character.isalnum() or character == "_"
        )
        for character in username
    ):
        return jsonify({
            "error": "Username may contain only letters, numbers, and underscores."
        }), 400

    if len(email) > 255 or "@" not in email:
        return jsonify({
            "error": "A valid email address is required."
        }), 400

    if not 8 <= len(password) <= 128:
        return jsonify({
            "error": "Password must contain 8 to 128 characters."
        }), 400

    try:
        existing_user = db.session.scalar(
            db.select(User).where(
                or_(
                    db.func.lower(User.username) == username.lower(),
                    db.func.lower(User.email) == email,
                )
            )
        )

        if existing_user:
            return jsonify({
                "error": "That username or email is already registered."
            }), 409

        user = User(username=username, email=email)
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        return jsonify({
            "message": "Account created successfully.",
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
            },
        }), 201

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "error": "That username or email is already registered."
        }), 409

    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "error": "Unable to create account."
        }), 500


@api_v1_bp.post("/auth/login")
def api_login():
    if not request.is_json:
        return jsonify({
            "error": "Content-Type must be application/json."
        }), 415

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Request body must be a JSON object."
        }), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "error": "Email and password are required."
        }), 400

    email = email.strip().lower()

    try:
        user = db.session.scalar(
            db.select(User).where(
                db.func.lower(User.email) == email
            )
        )

        if (
            not user
            or not user.is_active
            or not user.check_password(password)
        ):
            return jsonify({
                "error": "Invalid email or password."
            }), 401

        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                "username": user.username,
            },
        )

        return jsonify({
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in_seconds": 1800,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
            },
        }), 200

    except SQLAlchemyError:
        db.session.rollback()
        return jsonify({
            "error": "Unable to process login."
        }), 500


@api_v1_bp.get("/auth/me")
@jwt_required()
def api_me():
    identity = get_jwt_identity()

    try:
        user = db.session.get(User, int(identity))
    except (TypeError, ValueError):
        user = None

    if not user or not user.is_active:
        return jsonify({
            "error": "User not found or inactive."
        }), 401

    return jsonify({
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
        },
    }), 200
