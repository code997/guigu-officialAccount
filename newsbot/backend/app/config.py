from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """Application configuration settings loaded from environment variables"""
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra='ignore'
    )

    ADMIN_PASSWORD: str = Field(..., description="Admin password for authentication")
    JWT_SECRET_KEY: str = Field(
        ...,
        min_length=32,
        description="Secret key for JWT token signing (minimum 32 characters)"
    )
    JWT_EXPIRATION_DAYS: int = Field(
        default=7,
        description="JWT token expiration time in days"
    )
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@postgres:5432/newsbot",
        description="PostgreSQL database connection URL"
    )


def get_settings() -> Settings:
    """Get settings instance (lazy loading for tests)"""
    return Settings()


# Default settings instance
settings = get_settings()
