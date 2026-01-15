import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Default to file path for Docker volume
    DATABASE_URL: str = "sqlite:///./data/app.db"
    WEBHOOK_SECRET: str
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"

# We instantiate this to load vars
settings = Settings()