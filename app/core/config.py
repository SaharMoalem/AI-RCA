"""Application configuration and settings management."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "ai-rca"
    app_env: str = "development"
    log_level: str = "INFO"

    # Database
    database_url: str = "sqlite:///./artifacts/database.db"

    # Storage
    storage_root: Path = Path("./app/storage/artifacts")

    # ML/AI Settings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    random_seed: int = 42

    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_reload: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    def __init__(self, **kwargs):
        """Initialize settings and create storage directories."""
        super().__init__(**kwargs)
        # Ensure storage directories exist
        self.storage_root.mkdir(parents=True, exist_ok=True)
        (self.storage_root / "logs").mkdir(exist_ok=True)
        (self.storage_root / "metrics").mkdir(exist_ok=True)
        (self.storage_root / "clusters").mkdir(exist_ok=True)
        (self.storage_root / "reports").mkdir(exist_ok=True)


def get_settings() -> Settings:
    """Get settings instance (non-cached for testability)."""
    return Settings()
