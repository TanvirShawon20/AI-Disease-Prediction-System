import os
from pathlib import Path
from datetime import timedelta

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


class Config:

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY",
        os.getenv("SECRET_KEY", "dev-only-change-me")
    )

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)

    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"

    JWT_ERROR_MESSAGE_KEY = "message"

    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 300

    SQLALCHEMY_TRACK_MODIFICATIONS = False


class DevelopmentConfig(Config):

    SQLALCHEMY_DATABASE_URI = (
        f"sqlite:///{(BASE_DIR / 'instance' / 'dev.db').as_posix()}"
    )

    DEBUG = True


class ProductionConfig(Config):

    DEBUG = False

    SECRET_KEY = os.getenv("SECRET_KEY", "")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "")

    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    REMEMBER_COOKIE_SECURE = True
    REMEMBER_COOKIE_HTTPONLY = True

    if SQLALCHEMY_DATABASE_URI.startswith("postgres://"):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )

    elif SQLALCHEMY_DATABASE_URI.startswith("postgresql://"):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )



class TestingConfig(Config):

    TESTING = True
    DEBUG = False

    # Use an in-memory database exclusively for automated tests.
    SQLALCHEMY_DATABASE_URI = "sqlite://"

    # Test-only secrets. Never use these in production.
    SECRET_KEY = "test-secret-key-for-automated-testing-only-123456"
    JWT_SECRET_KEY = "jwt-test-secret-key-for-automated-testing-only-123456"

    WTF_CSRF_ENABLED = False

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=30)


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig
}
