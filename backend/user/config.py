"""Settings, read from .env or from environment variables."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent / ".env",
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,  # Keeps secrets out of error messages
    )

    database_url: str
    jwt_secret: str = Field(min_length=32)
    service_key: str = Field(min_length=32)
    resume_url: str
    interview_url: str
    evaluation_url: str
    speech_url: str
    client_ip_header: str | None = None


settings = Settings()
