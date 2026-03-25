from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # LLM Providers
    openai_api_key: str = Field("", env="OPENAI_API_KEY")
    anthropic_api_key: str = Field("", env="ANTHROPIC_API_KEY")
    google_api_key: str = Field("", env="GOOGLE_API_KEY")
    openai_model: str = Field("gpt-4o", env="OPENAI_MODEL")

    # Browser
    browser_headless: bool = Field(False, env="BROWSER_HEADLESS")

    # Duel
    duel_time_limit: int = Field(300, env="DUEL_TIME_LIMIT")

    # Database
    database_url: str = Field(
        "sqlite+aiosqlite:///data/agentduel.db", env="DATABASE_URL"
    )

    # Server
    log_level: str = Field("INFO", env="LOG_LEVEL")
    api_host: str = Field("0.0.0.0", env="API_HOST")
    api_port: int = Field(8000, env="API_PORT")
    frontend_url: str = Field("http://localhost:5173", env="FRONTEND_URL")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
