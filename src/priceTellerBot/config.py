"""Environment-backed application settings."""

from functools import lru_cache
import os
from pathlib import Path


class Settings:
    def __init__(self) ->  None:
        database_url = "postgresql+psycopg://localhost/ethiobuild_price_ai"
        file_values: dict[str, str] = {}
        env_file = Path(".env")
        if env_file.is_file():
            for line in env_file.read_text(encoding="utf-8").splitlines():
                key, separator, value = line.partition("=")
                if separator and not key.lstrip().startswith("#"):
                    file_values[key.strip()] = value.strip().strip("\"'")

        self.database_url = os.environ.get("DATABASE_URL", file_values.get("DATABASE_URL", database_url))
        self.jwt_secret_key = os.environ.get("JWT_SECRET_KEY", file_values.get("JWT_SECRET_KEY", ""))
        self.access_token_expire_minutes = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", file_values.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30")))
        if self.access_token_expire_minutes < 1:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be at least 1")
        self.telegram_bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", file_values.get("TELEGRAM_BOT_TOKEN", ""))
        self.telegram_bot_mode = os.environ.get("TELEGRAM_BOT_MODE", file_values.get("TELEGRAM_BOT_MODE", "polling")).lower()
        self.telegram_webhook_url = os.environ.get("TELEGRAM_WEBHOOK_URL", file_values.get("TELEGRAM_WEBHOOK_URL", ""))
        self.telegram_webhook_secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", file_values.get("TELEGRAM_WEBHOOK_SECRET", ""))
        self.telegram_webhook_host = os.environ.get("TELEGRAM_WEBHOOK_HOST", file_values.get("TELEGRAM_WEBHOOK_HOST", "0.0.0.0"))
        self.telegram_webhook_port = int(os.environ.get("TELEGRAM_WEBHOOK_PORT", file_values.get("TELEGRAM_WEBHOOK_PORT", "8081")))
        self.price_api_base_url = os.environ.get("PRICE_API_BASE_URL", file_values.get("PRICE_API_BASE_URL", "http://127.0.0.1:8000/api/v1"))
        self.price_api_email = os.environ.get("PRICE_API_EMAIL", file_values.get("PRICE_API_EMAIL", ""))
        self.price_api_password = os.environ.get("PRICE_API_PASSWORD", file_values.get("PRICE_API_PASSWORD", ""))


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()
