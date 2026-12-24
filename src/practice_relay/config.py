"""Typed application settings. Every module reads configuration from here."""

from datetime import date
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./practice_relay.db"
    data_dir: Path = REPO_ROOT / "data"
    # "Today" is configurable: against the real calendar every sample account looks months stale.
    today: date = date(2026, 9, 1)
    log_level: str = "INFO"

    # AI is optional. No key -> rules mode.
    anthropic_api_key: str | None = None
    ai_model: str = "claude-opus-5-5"
    ai_effort: str = "low"
    ai_timeout_seconds: float = 30.0
    ai_extract_on_startup: bool = True

    @property
    def ai_enabled(self) -> bool:
        return bool(self.anthropic_api_key)


class AttentionWeights(BaseSettings):
    """Every scoring weight and threshold in one place (NFR2.3). Override with ATTN_* env vars."""

    model_config = SettingsConfigDict(env_prefix="ATTN_", extra="ignore")

    overdue_us: int = 50
    overdue_per_day: int = 5
    overdue_cap: int = 30
    due_soon_us: int = 35
    due_soon_days: int = 2
    deadline: int = 20
    deadline_window_days: int = 45
    unanswered_offer: int = 25
    offer_min_days: int = 5
    prospect_quiet: int = 15
    quiet_days: int = 21
    prospect_quiet_cap: int = 15
    customer_check_in: int = 15
    check_in_days: int = 90
    expansion: int = 10
    product_request: int = 5
    waiting_on_them: int = 5
    waiting_window_days: int = 30
    urgent_at: int = 50
    soon_at: int = 20
    default_due_business_days: int = 3
