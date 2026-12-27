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
    groq_api_key: str
    aws_endpoint_url_s3: str | None = None
    aws_region: str | None = None
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    storage_bucket: str = "resumes"


settings = Settings()
