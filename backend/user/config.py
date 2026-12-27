"""Settings, read from .env or from environment variables."""

from pathlib import Path
from typing import Annotated

from pydantic import AfterValidator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# A "/" at the end of an address would break every call to that service.
ServiceUrl = Annotated[str, AfterValidator(lambda address: address.rstrip("/"))]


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
    resume_url: ServiceUrl
    interview_url: ServiceUrl
    evaluation_url: ServiceUrl
    speech_url: ServiceUrl
    client_ip_header: str | None = None


settings = Settings()
