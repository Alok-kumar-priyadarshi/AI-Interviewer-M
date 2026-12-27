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
    # American (a), British (b) or Indian (h) accent, female (f) or male (m), then the name
    voice: str = Field("af_heart", pattern=r"^[abh][fm]_[a-z]+$")
    voice_speed: float = Field(1.0, ge=0.7, le=1.3)


settings = Settings()
