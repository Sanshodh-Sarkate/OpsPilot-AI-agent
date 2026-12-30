from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Application settings strictly loaded from backend/.env."""

    APP_NAME: str = "OpsPilot"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Required from .env (no hardcoded credentials)
    DATABASE_URL: str
    JWT_SECRET_KEY: str

    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    OPENAI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    LLM_MODEL: str = "openai/gpt-oss-20b"

    MAX_AGENT_ITERATIONS: int = 10
    TOOL_TIMEOUT_SECONDS: int = 30
    ENCRYPTION_KEY: str

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()