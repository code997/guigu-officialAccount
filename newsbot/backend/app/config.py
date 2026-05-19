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
    WECHAT_APP_ID: str = Field(default="", description="WeChat Official Account AppID")
    WECHAT_APP_SECRET: str = Field(default="", description="WeChat Official Account AppSecret")
    WECHAT_AUTO_PUBLISH: bool = Field(
        default=False,
        description="If true, submit draft to freepublish after creation",
    )
    WECHAT_ARTICLE_AUTHOR: str = Field(
        default="硅谷信号",
        description="图文作者署名；若超过微信 API 字节上限则省略，由公众号名称展示",
    )
    OLLAMA_BASE_URL: str = Field(
        default="http://host.docker.internal:11434",
        description="Ollama API，用于超长标题压缩",
    )
    OLLAMA_MODEL: str = Field(
        default="qwen2.5:3b",
        description="Ollama 模型名",
    )
    WECHAT_TITLE_USE_LLM: bool = Field(
        default=True,
        description="标题超限时是否调用 LLM 总结（否则仅在标点处截断）",
    )


def get_settings() -> Settings:
    """Get settings instance (lazy loading for tests)"""
    return Settings()


# Default settings instance
settings = get_settings()
