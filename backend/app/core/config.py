from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- Server ---
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    # Comma-separated list of origins allowed to call this API (the frontend's dev/prod URL).
    CORS_ORIGINS: str = "http://localhost:5173"

    # --- Database ---
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/sales_call_agent"

    # --- ElevenLabs webhook ---
    WEBHOOK_SECRET: str = ""
    WEBHOOK_SIGNATURE_TOLERANCE_SECS: int = 1800

    # --- ElevenLabs batch calling API ---
    ELEVENLABS_API_KEY: str = ""
    ELEVENLABS_AGENT_ID: str = ""
    ELEVENLABS_PHONE_NUMBER_ID: str = ""
    ELEVENLABS_BATCH_CALLING_URL: str = "https://api.elevenlabs.io/v1/convai/batch-calling/submit"
    DRY_RUN_BATCH_CALLS: bool = False

    # --- Logging ---
    LOG_LEVEL: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
