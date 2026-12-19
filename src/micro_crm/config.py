"""Typed application settings. Every module reads configuration from here."""

from datetime import date
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./micro_crm.db"
    data_dir: Path = REPO_ROOT / "data"
    # "Today" is configurable: against the real calendar every sample account looks months stale.
    today: date = date(2026, 9, 1)
    log_level: str = "INFO"

    # AI is optional. No key -> rules mode.
    anthropic_api_key: str | None = None
    ai_model: str = "claude-opus-5-5"
    ai_effort: str = "low"
    ai_timeout_seconds: float = 30.0

    @property
    def ai_enabled(self) -> bool:
        return bool(self.anthropic_api_key)
