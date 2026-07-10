"""Configuration contract — the single source of truth for settings shape.

Only **infrastructure** values live in ENV (TZ §17). Platform and AI keys are
never here: they are entered via UI and stored AES-256-GCM encrypted in the DB.
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded from ENV (infra only)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ─── Runtime ────────────────────────────────────────────────────
    env: str = Field(default="dev", description="dev | prod | debug")

    # ─── Database / brokers ─────────────────────────────────────────
    postgres_dsn: str = "postgresql+asyncpg://jobpilot:jobpilot@localhost:5432/jobpilot"
    redis_url: str = "redis://localhost:6379/0"
    rabbitmq_url: str = "amqp://jobpilot:jobpilot@localhost:5672//"

    # ─── MinIO / object storage ─────────────────────────────────────
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "jobpilot"
    minio_secret_key: str = "jobpilot-secret"
    minio_bucket: str = "jobpilot"
    minio_secure: bool = False

    # ─── Crypto / auth ──────────────────────────────────────────────
    secret_encryption_key: str = "CHANGE_ME_32_BYTE_BASE64_KEY_____________"
    jwt_secret: str = "CHANGE_ME_JWT_SECRET"
    auth_access_cookie_name: str = "jp_access"
    jwt_access_ttl: int = 900
    jwt_refresh_ttl: int = 86_400
    jwt_refresh_ttl_remember: int = 2_592_000

    # ─── Grafana ────────────────────────────────────────────────────
    grafana_admin_user: str = "admin"
    grafana_admin_password: str = "admin"

    # ─── TLS / domain ───────────────────────────────────────────────
    domain: str = "jobpilot.local"
    acme_email: str = "admin@jobpilot.local"

    # ─── App infra ──────────────────────────────────────────────────
    allowed_hosts: str = "localhost,127.0.0.1"
    cors_origins: str = "http://localhost:5173"
    deploy_port: int = 22

    # ─── Autopilot / auto-apply (operational tuning) ────────────────
    autopilot_scan_interval_seconds: int = 300  # как часто beat запускает авто-отклик (5 мин)
    status_sync_interval_seconds: int = 600  # как часто синхронизируются статусы откликов (10 мин)
    autopilot_daily_limit_default: int = 10  # дневной лимит откликов для нового пользователя
    autopilot_apply_jitter_min: float = 8.0  # мин. пауза между двумя отправками, сек (анти-бан)
    autopilot_apply_jitter_max: float = 25.0  # макс. пауза между двумя отправками, сек (анти-бан)

    @property
    def is_dev(self) -> bool:
        return self.env == "dev"

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"

    @property
    def allowed_hosts_list(self) -> list[str]:
        return [h.strip() for h in self.allowed_hosts.split(",") if h.strip()]

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]
