import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    EXOTEL_SID: str = "datamooai2"
    EXOTEL_API_KEY: str = "7f87e8c7339a50ef9ebbe463b841d1f280931beed35ddc82"  # Usually a random string, sometimes same as SID
    EXOTEL_TOKEN: str = "20f7404f4f9895163a47b554b494986dc8f20f18c81a5a83"
    EXOTEL_CALLER_ID: str = "09513886363"
    SARVAM_API_KEY: str = "sk_jx3u23hg_BrsaGkam4jAMa2sZWbSHiFWY"
    SARVAM_APP_ID: str = "sk_jx3u23hg_BrsaGkam4jAMa2sZWbSHiFWY"
    PUBLIC_URL: str = "https://strobe-shakiness-unsaddle.ngrok-free.dev"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:root@localhost:5432/callcenter_db"

    class Config:
        env_file = ".env"

settings = Settings()
