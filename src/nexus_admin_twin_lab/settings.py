from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ATL_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "dev"
    app_name: str = "Nexus Admin Twin Lab"
    app_version: str = "0.4.0"
    database_url: str = "sqlite:///./data/admin_twin_lab.db"
    data_dir: Path = Path("./data")
    evidence_dir: Path = Path("./data/evidence")
    scenario_dir: Path = Path("./scenarios")
    contract_dir: Path = Path("./contracts")
    compatibility_mode: Literal["public-spec", "live-conformance"] = "public-spec"
    live_conformance_required: bool = False
    public_spec_level: str = "S4"
    auth_mode: Literal["disabled", "api-key"] = "disabled"
    api_key: str = "dev-only-change-me"
    auto_seed: bool = True
    auto_seed_scenario: str = "license-normal"
    default_page_size: int = Field(default=200, ge=1, le=1000)
    retry_max_attempts: int = Field(default=3, ge=1, le=10)
    retry_base_seconds: float = Field(default=0.05, ge=0, le=60)
    event_backend: Literal["outbox", "nats"] = "outbox"
    nats_url: str = "nats://127.0.0.1:4222"
    valkey_url: str = "redis://127.0.0.1:6379/0"
    workflow_lock_backend: Literal["disabled", "valkey"] = "disabled"
    workflow_lock_ttl_seconds: float = Field(default=120.0, gt=0, le=3600)
    workflow_lock_heartbeat_seconds: float = Field(default=30.0, ge=0, le=1200)
    evidence_backend: Literal["filesystem", "s3"] = "filesystem"
    s3_endpoint_url: str | None = None
    s3_bucket: str = "nexus-admin-twin-evidence"
    s3_access_key: str | None = None
    s3_secret_key: str | None = None
    production_hostname_denylist: list[str] = [
        "okta.com",
        "microsoft.com",
        "graph.microsoft.com",
        "catonetworks.com",
        "freshservice.com",
        "box.com",
        "zoom.us",
    ]

    @property
    def static_dir(self) -> Path:
        return Path(__file__).resolve().parent / "static"

    def ensure_directories(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.contract_dir.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
