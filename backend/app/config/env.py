from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Runtime configuration. Values come from environment variables or .env files."""

    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR / ".env", PROJECT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: str = "development"
    app_name: str = "Kora API"
    api_base_url: str = "http://localhost:8000"
    frontend_base_url: str = "http://localhost:3000"
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database (SQLAlchemy URL). PostgreSQL is required.
    database_url: str = "postgresql+psycopg://kora:kora@localhost:5432/kora"
    auto_create_tables: bool = True
    seed_demo_data: bool = True

    # Auth
    jwt_secret: str = "dev-only-change-this-secret-before-production"
    jwt_expire_minutes: int = 720
    expose_demo_credentials: bool = True
    demo_admin_email: str = "admin@kora.rw"
    demo_admin_password: str = "kora-admin"
    demo_customer_phone: str = "0788123456"
    demo_customer_pin: str = "1234"

    # Pilot settings
    pilot_pool_rwf: int = 3_000_000
    due_soon_days: int = 3
    lockout_grace_days: int = 2
    reminder_days_before: int = 1
    auto_unlock_after_payment: bool = True

    # Mobile money collections
    payment_provider: Literal["mock", "paypack"] = "mock"
    paypack_base_url: str = "https://payments.paypack.rw/api"
    paypack_client_id: str = ""
    paypack_client_secret: str = ""
    paypack_webhook_mode: str = ""
    payment_webhook_secret: str = ""

    # Device lockout (MDM)
    lockout_provider: Literal["mock", "webhook"] = "mock"
    mdm_webhook_url: str = ""
    mdm_webhook_secret: str = ""

    # WhatsApp Business / SMS reminders
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_api_version: str = "v20.0"

    # Uploads
    upload_dir: str = str(BACKEND_DIR / "uploads")
    max_upload_mb: int = 5

    # Scheduler
    enable_scheduler: bool = False
    overdue_job_hour: int = 7
    overdue_job_minute: int = 0

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}

    @property
    def origins(self) -> list[str]:
        return [item.strip() for item in self.allowed_origins.split(",") if item.strip()]

    @property
    def mock_payments(self) -> bool:
        return self.payment_provider == "mock"

    @property
    def mock_lockout(self) -> bool:
        return self.lockout_provider == "mock"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
