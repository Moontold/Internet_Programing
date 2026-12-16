from typing import Any, Optional
from zoneinfo import ZoneInfo

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения: читаются из .env, в коде значений по умолчанию для секретов нет."""

    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    postgres_db: str
    postgres_user: str
    postgres_password: str
    db_host: str = 'postgres'
    db_port: int = 5432

    # Учётка репетитора создаётся из этих значений при первом старте backend
    tutor_login: str = Field(min_length=3, max_length=64)
    tutor_password: str = Field(min_length=8)
    tutor_name: str = 'Репетитор'

    app_origin: str = 'http://localhost'
    app_timezone: str = 'Europe/Moscow'
    session_days: int = 30
    schedule_horizon_weeks: int = Field(default=12, ge=1, le=52)
    upload_dir: str = '/data/uploads'
    # Должен совпадать с client_max_body_size в frontend/nginx.conf
    max_upload_mb: int = Field(default=50, ge=1)

    # Напоминания worker'а: за сколько до занятия, через сколько после него и окно назад
    notify_lead_hours: int = Field(default=24, ge=1)
    notify_tutor_lead_minutes: int = Field(default=30, ge=1)
    notify_homework_delay_minutes: int = Field(default=60, ge=1)
    notify_homework_window_hours: int = Field(default=24, ge=1)
    notifications_keep_days: int = Field(default=90, ge=1)

    # Бот ВКонтакте: при пустом vk_group_token бот и доставщик не стартуют
    vk_group_token: str = ''
    vk_group_id: Optional[int] = None
    vk_link_code_ttl_minutes: int = Field(default=15, ge=1)

    @field_validator('vk_group_id', mode='before')
    @classmethod
    def _empty_vk_group_id(cls, value: Any) -> Any:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return value

    @property
    def vk_enabled(self) -> bool:
        return bool(self.vk_group_token.strip())

    @property
    def vk_community_url(self) -> Optional[str]:
        return f'https://vk.me/club{self.vk_group_id}' if self.vk_group_id else None

    @property
    def database_url(self) -> str:
        return (
            f'postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}'
            f'@{self.db_host}:{self.db_port}/{self.postgres_db}'
        )

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.app_timezone)

    @property
    def cookie_secure(self) -> bool:
        """Cookie сессии получает флаг Secure, когда сайт открыт по HTTPS."""
        return self.app_origin.startswith('https://')


settings = Settings()
