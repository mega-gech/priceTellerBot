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


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()
