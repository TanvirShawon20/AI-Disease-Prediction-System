import os
from pathlib import Path
from flask import render_template

from flask import Flask, jsonify

from config import config
from app.extensions import (
    db,
    migrate,
    login_manager,
    csrf,
    jwt,
    cache,
)



def create_app(config_name=None):
    app = Flask(
        __name__,
        instance_relative_config=True,
        static_folder="statics",
    )

    env_name = config_name or os.getenv(
        "FLASK_CONFIG",
        "development",
    )

    if env_name not in config:
        raise ValueError(
            f"Unknown configuration: {env_name}"
        )

    app.config.from_object(config[env_name])

    Path(app.instance_path).mkdir(
        parents=True,
        exist_ok=True,
    )

    if env_name == "production":

        required_variables = {
            "SECRET_KEY": app.config.get("SECRET_KEY"),
            "JWT_SECRET_KEY": app.config.get("JWT_SECRET_KEY"),
            "DATABASE_URL": app.config.get("SQLALCHEMY_DATABASE_URI"),
        }

        missing_variables = [
            name
            for name, value in required_variables.items()
            if not value
        ]

        if missing_variables:
            raise RuntimeError(
                "Missing production configuration: "
                + ", ".join(missing_variables)
            )

        if len(app.config["SECRET_KEY"]) < 32:
            raise RuntimeError(
                "SECRET_KEY must be at least 32 characters long."
            )

        if len(app.config["JWT_SECRET_KEY"]) < 32:
            raise RuntimeError(
                "JWT_SECRET_KEY must be at least 32 characters long."
            )

        if (
            app.config["SECRET_KEY"]
            == app.config["JWT_SECRET_KEY"]
        ):
            raise RuntimeError(
                "SECRET_KEY and JWT_SECRET_KEY must be different."
            )
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    jwt.init_app(app)
    @jwt.unauthorized_loader
    def handle_missing_jwt_token(error):
        return {
            "success": False,
            "message": "Authentication token is required."
        }, 401


    @jwt.invalid_token_loader
    def handle_invalid_jwt_token(error):
        return {
            "success": False,
            "message": "Invalid authentication token."
        }, 401


    @jwt.expired_token_loader
    def handle_expired_jwt_token(jwt_header, jwt_payload):
        return {
            "success": False,
            "message": "Authentication token has expired. Please log in again."
        }, 401


    @jwt.revoked_token_loader
    def handle_revoked_jwt_token(jwt_header, jwt_payload):
        return {
            "success": False,
            "message": "Authentication token has been revoked."
        }, 401


    @jwt.needs_fresh_token_loader
    def handle_fresh_token_required(jwt_header, jwt_payload):
        return {
            "success": False,
            "message": "A fresh authentication token is required."
        }, 401
    cache.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to continue."
    login_manager.login_message_category = "warning"

    from app.models import (
        User,
        PredictionHistory,
        DiseaseInfo,
        PredictionFeedback,
    )

    from app.auth import auth_bp
    from app.api import api_bp
    from app.api_v1 import api_v1_bp

    app.register_blueprint(
        auth_bp,
        url_prefix="/auth",
    )

    app.register_blueprint(
        api_bp,
        url_prefix="/api",
    )

    app.register_blueprint(
        api_v1_bp,
        url_prefix="/api/v1",
    )

    # Register interactive API documentation.
    from app.documentation.api import register_api_documentation

    register_api_documentation(app)


    @app.get("/")
    def index():
        return render_template("index.html")
    

    @app.get("/health")
    def health():
        return jsonify({
            "status": "ok",
        })

    return app


@login_manager.user_loader
def load_user(user_id):
    from app.models import User

    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None