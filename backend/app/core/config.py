from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional
import os


def normalize_database_url(url: str) -> str:
    """Convert legacy postgres:// URIs (Render/Heroku) to SQLAlchemy 2.0 postgresql://."""
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://"):]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    ENVIRONMENT: str = "development"
    PROJECT_NAME: str = "AI Career Copilot"
    API_V1_PREFIX: str = "/api/v1"
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # Database
    DATABASE_URL: str = "sqlite:///./career_copilot.db"

    # Security & Rate Limiting
    JWT_SECRET: str = "production-ready-super-secret-key-change-in-production-min-32-chars-long"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_DEFAULT_PER_MINUTE: int = 120
    RATE_LIMIT_AUTH_PER_MINUTE: int = 20
    SECURITY_HEADERS_ENABLED: bool = True

    # CORS
    FRONTEND_URL: Optional[str] = None
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000"
    ]

    @model_validator(mode="after")
    def _apply_production_normalizations(self):
        self.DATABASE_URL = normalize_database_url(self.DATABASE_URL)
        if self.FRONTEND_URL:
            cleaned = self.FRONTEND_URL.rstrip("/")
            if cleaned and cleaned not in self.CORS_ORIGINS:
                self.CORS_ORIGINS = [*self.CORS_ORIGINS, cleaned]
        return self

    # AI Configuration
    DEFAULT_AI_PROVIDER: str = "gemini"  # gemini, openai, anthropic, demo
    GEMINI_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None

    # GitHub OAuth
    GITHUB_CLIENT_ID: Optional[str] = None
    GITHUB_CLIENT_SECRET: Optional[str] = None
    GITHUB_REDIRECT_URI: str = "http://localhost:3000/api/auth/github/callback"

    # Payments / Subscriptions
    PAYMENT_PROVIDER: str = "stripe"
    STRIPE_SECRET_KEY: Optional[str] = None
    STRIPE_WEBHOOK_SECRET: Optional[str] = None
    STRIPE_PUBLISHABLE_KEY: Optional[str] = None
    RAZORPAY_KEY_ID: Optional[str] = None
    RAZORPAY_KEY_SECRET: Optional[str] = None

    # Storage Configuration
    STORAGE_PROVIDER: str = "local"  # local, s3
    STORAGE_LOCAL_DIR: str = "uploads"
    STORAGE_MAX_FILE_SIZE_BYTES: int = 10 * 1024 * 1024  # 10MB
    S3_BUCKET_NAME: Optional[str] = None
    S3_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None

    # Email & Notifications Configuration
    EMAIL_PROVIDER: str = "console"  # console, smtp, resend
    EMAIL_FROM: str = "notifications@aicareercopilot.com"
    EMAIL_FROM_NAME: str = "AI Career Copilot"
    RESEND_API_KEY: Optional[str] = None
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None

settings = Settings()
