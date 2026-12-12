"""Application configuration loaded exclusively from environment variables."""

import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def normalize_database_url(raw_url: str) -> str:
    """Convert Render-style postgres:// URLs into SQLAlchemy postgresql+psycopg2://."""
    url = (raw_url or "").strip()
    if not url:
        return f"sqlite:///{(BASE_DIR / 'smartbite.db').as_posix()}"
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://") :]
    return url


class Settings:
    """Runtime settings sourced from environment variables."""

    def __init__(self) -> None:
        self.app_name: str = "SmartBite — Smart Food Ordering and Route Optimization System"
        self.database_url: str = normalize_database_url(os.getenv("DATABASE_URL", ""))
        self.jwt_secret: str = os.getenv("JWT_SECRET", "dev-only-change-jwt-secret-in-env")
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))
        self.admin_email: str = os.getenv("ADMIN_EMAIL", "").strip().lower()
        self.admin_password: str = os.getenv("ADMIN_PASSWORD", "")
        self.delivery_fee: float = float(os.getenv("DELIVERY_FEE", "40"))
        self.free_delivery_threshold: float = float(os.getenv("FREE_DELIVERY_THRESHOLD", "499"))


@lru_cache
def get_settings() -> Settings:
    return Settings()
