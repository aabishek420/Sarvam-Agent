import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    EXOTEL_SID: str
    EXOTEL_API_KEY: str
    EXOTEL_TOKEN: str
    EXOTEL_CALLER_ID: str

    SARVAM_API_KEY: str
    SARVAM_APP_ID: str

    PUBLIC_URL: str
    DATABASE_URL: str

    class Config:
        env_file = ".env"

settings = Settings()