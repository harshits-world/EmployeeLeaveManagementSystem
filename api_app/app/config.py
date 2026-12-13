from dotenv import load_dotenv
load_dotenv()

import os
from datetime import timedelta

BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..")
)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "development-only-secret")
    JWT_SECRET_KEY = os.environ.get(
        "JWT_SECRET_KEY", "development-only-jwt-secret"
    )

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(BASE_DIR, "employee_leave.db")
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)

    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 60
