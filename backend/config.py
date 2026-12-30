import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


class Settings:
    APP_NAME = os.getenv(
        "APP_NAME",
        "College Student Management Portal"
    )

    APP_ENV = os.getenv("APP_ENV", "development")

    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        __import__("secrets").token_urlsafe(48)
    )

    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )

    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "sqlite:///college.db"
    )

    DEFAULT_ATTENDANCE_THRESHOLD = float(
        os.getenv("DEFAULT_ATTENDANCE_THRESHOLD", "75")
    )


settings = Settings()
