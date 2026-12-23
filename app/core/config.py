"""Central configuration for Home Intelligence."""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Environment-backed settings. Secrets are never stored in source code."""

    app_name: str = "Home Intelligence"
    app_version: str = "0.2.0"
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY") or None
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    app_host: str = os.getenv("APP_HOST", "127.0.0.1")
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    database_path: str = os.getenv("DATABASE_PATH", "data/home_intelligence.db")


settings = Settings()
