"""Central configuration for Home Intelligence."""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    app_name: str = "Home Intelligence"
    app_version: str = "0.4.0"
    groq_api_key: str | None = (os.getenv("GROQ_API_KEY") or "").strip() or None
    groq_model: str = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    app_host: str = os.getenv("APP_HOST", "127.0.0.1")
    app_port: int = int(os.getenv("APP_PORT", "8000"))
    database_path: str = os.getenv("DATABASE_PATH", "data/home_intelligence.db")
    app_access_password: str | None = os.getenv("APP_ACCESS_PASSWORD") or None\n    home_assistant_url: str | None = (os.getenv("HOME_ASSISTANT_URL") or "").strip().rstrip("/") or None\n    home_assistant_token: str | None = (os.getenv("HOME_ASSISTANT_TOKEN") or "").strip() or None\n    home_assistant_timeout: float = float(os.getenv("HOME_ASSISTANT_TIMEOUT", "5"))


settings = Settings()
