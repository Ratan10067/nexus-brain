"""
NexusBrain — Central Application Configuration.

Manages environment variables, Local SLM endpoints, Gemini API keys,
Vector DB configurations, and Telegram integration parameters.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """NexusBrain central application settings."""

    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App Info ────────────────────────────────────────────────────────
    app_name: str = "NexusBrain"
    app_version: str = "1.0.0"
    app_env: Literal["development", "production", "test"] = "development"
    log_level: str = "INFO"
    secret_key: str = "nexus-brain-development-secret-key-change-in-production"

    # ── Database ────────────────────────────────────────────────────────
    # Default to zero-setup high-speed Async SQLite with effortless Postgres toggle
    database_url: str = f"sqlite+aiosqlite:///{_PROJECT_ROOT}/backend/nexus_brain.db"
    database_url_sync: str = f"sqlite:///{_PROJECT_ROOT}/backend/nexus_brain.db"

    # ── Local SLM Layer (Ollama / llama.cpp) ─────────────────────────────
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "gemma3n:e2b"  # Fast 2-4B SLM for <50ms local intent classification
    ollama_timeout_seconds: float = 30.0

    # ── Frontier Cloud Layer (Gemini 2.0) ────────────────────────────────
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # ── Embeddings & Vector Memory (Qdrant) ──────────────────────────────
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_path: str | None = str(_PROJECT_ROOT / "backend/qdrant_storage")  # Embedded Qdrant fallback

    # ── Redis / Background Jobs ──────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Telegram Bot ─────────────────────────────────────────────────────
    telegram_bot_token: str = ""
    telegram_allowed_user_id: int | None = None
    telegram_webhook_secret: str = "nexus-telegram-webhook-secret"

    # ── Frontend ────────────────────────────────────────────────────────
    frontend_url: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    """Retrieve cached application settings singleton."""
    return Settings()
