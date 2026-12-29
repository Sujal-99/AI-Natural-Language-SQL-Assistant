from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BACKEND_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "dlite Natural Language SQL Analytics"
    API_PREFIX: str = "/api"

    APP_DATABASE_URL: str = f"sqlite:///{(DATA_DIR / 'app.db').as_posix()}"
    ANALYTICS_DATABASE_URL: str = f"sqlite:///{(DATA_DIR / 'analytics.db').as_posix()}"

    JWT_SECRET_KEY: str = "dlite-dev-secret-key-change-in-production-9f4a2e"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    LLM_PROVIDER: str = "local"  # local | openai | gemini
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    MAX_QUERY_ROWS: int = 200
    QUERY_TIMEOUT_SECONDS: int = 10
    BUSINESS_TIMEZONE: str = "UTC"
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]


settings = Settings()
