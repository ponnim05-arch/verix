"""Runtime configuration. No hardcoded keys or thresholds (CLAUDE.md rule 8)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="VERIX_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./verix.db"
    storage_dir: Path = Path("./storage")
    config_path: Path = REPO_ROOT / "configs" / "default.yaml"
    provider: str = "fake"
    hosted_api_key: str = ""
    hosted_model: str = ""
    cors_origins: str = "http://localhost:5173"
    storage_backend: str = "local"  # "local" (disk) or "supabase" (Supabase Storage)
    supabase_url: str = ""
    supabase_service_key: str = ""  # server-side secret; set only through the host's environment
    supabase_bucket: str = "verix-documents"


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def load_yaml_config() -> dict[str, Any]:
    path = get_settings().config_path
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text())
    return data if isinstance(data, dict) else {}
