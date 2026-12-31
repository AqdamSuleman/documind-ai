"""Shared configuration for the startup check and API."""

import logging
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from .exceptions import ConfigurationError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DOCUMIND_",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    db_host: str = Field(default="127.0.0.1", min_length=1)
    db_port: int = Field(default=5432, ge=1, le=65535)
    db_name: str = Field(default="documind", min_length=1)
    db_user: str = Field(default="documind", min_length=1)
    db_password: SecretStr | None = None


def load_settings(env_file: str | Path | None = ".env") -> Settings:
    """Process variables override the optional file, which overrides defaults."""
    try:
        return Settings(_env_file=env_file)
    except ValidationError as exc:
        # Only report field names and constraints, never supplied values.
        errors = exc.errors(include_input=False, include_url=False)
        messages = [
            f"Invalid DOCUMIND_{error['loc'][0].upper()}. {error['msg']}."
            for error in errors
        ]
        raise ConfigurationError("\n".join(messages)) from None
    except (OSError, UnicodeError):
        raise ConfigurationError("Cannot read the settings file as UTF-8.") from None


def configure_logging(settings: Settings) -> None:
    """Keep diagnostic messages separate from normal command output."""
    logging.basicConfig(
        level=settings.log_level,
        format="%(levelname)s %(name)s %(message)s",
    )
    logging.getLogger("documind").debug("Loaded settings for %s", settings.environment)
