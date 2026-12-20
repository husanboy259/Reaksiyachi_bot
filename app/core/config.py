"""Application configuration loaded from environment variables.

All secrets are read from the environment (or a local ``.env`` file) so that
nothing sensitive is ever hard-coded in the source tree.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import ReactionMode


class Settings(BaseSettings):
    """Strongly typed application settings.

    ``admin_ids`` is kept as a raw comma separated string to avoid the JSON
    decoding quirks of pydantic-settings for complex env values. Use
    :attr:`admin_id_list` to get the parsed list of integers.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Telegram
    bot_token: str = ""
    bot_tokens: str = ""
    admin_ids: str = ""

    # Persistence
    database_url: str = "postgresql+asyncpg://reaksiyachi:reaksiyachi@localhost:5432/reaksiyachi"
    redis_url: str = ""

    # HTTP API / dashboard
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    dashboard_url: str = ""
    dashboard_password: str = "change-me-please"
    secret_key: str = "insecure-development-secret-change-me"
    encryption_key: str = ""

    # Behaviour
    default_language: str = "uz"
    default_reaction_mode: str = "manual"
    reaction_variants: int = 5
    log_level: str = "INFO"
    sql_echo: bool = False
    run_bot: bool = True

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        if not isinstance(value, str):
            return value
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return f"postgresql+asyncpg://{value[len(prefix):]}"
        return value

    @property
    def admin_id_list(self) -> list[int]:
        """Parsed list of Telegram IDs with administrator rights."""

        result: list[int] = []
        for chunk in self.admin_ids.replace(";", ",").split(","):
            chunk = chunk.strip()
            if not chunk:
                continue
            try:
                result.append(int(chunk))
            except ValueError:
                continue
        return result

    @property
    def bot_token_list(self) -> list[str]:
        raw = self.bot_tokens or self.bot_token
        tokens: list[str] = []
        for chunk in raw.replace(";", ",").replace("\n", ",").split(","):
            token = chunk.strip()
            if token and ":" in token and token not in tokens:
                tokens.append(token)
        return tokens

    @property
    def bot_configured(self) -> bool:
        return len(self.bot_token_list) > 0

    @property
    def default_reaction_mode_value(self) -> str:
        """Normalized reaction mode, falling back to manual on bad input."""

        value = self.default_reaction_mode.strip().lower()
        try:
            return ReactionMode(value).value
        except ValueError:
            return ReactionMode.MANUAL.value

    @property
    def redis_enabled(self) -> bool:
        return bool(self.redis_url.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
