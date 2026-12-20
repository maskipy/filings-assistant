from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    voyage_api_key: SecretStr
    groq_api_key: SecretStr
    cerebras_api_key: SecretStr | None = None
    answer_provider: Literal["groq", "cerebras"] = "groq"


settings = Settings()
