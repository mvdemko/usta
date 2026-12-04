from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
    )

    anthropic_api_key: str
    geocodio_api_key: str
    home_address: str
    # Port for the local static server that serves the tournament map
    map_port: int = 8000


settings = Settings()
