"""Centralized application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    app_name: str = "FastAPI Calculator"

    app_env: Literal[
        "development",
        "testing",
        "production"
    ] = "development"

    debug: bool = False

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL"
    ] = "INFO"

    db_host: str = Field(
        default="localhost",
        min_length=1
    )

    db_port: int = Field(
        default=5432,
        ge=1,
        le=65535
    )

    db_name: str = Field(
        default="calculator_db",
        min_length=1
    )

    db_user: str = Field(
        default="postgres",
        min_length=1
    )

    db_password: SecretStr = Field(
        min_length=1
    )

    @property
    def database_url(self) -> URL:
        """Construct the SQLAlchemy PostgreSQL connection URL."""

        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached application settings instance."""

    return Settings()