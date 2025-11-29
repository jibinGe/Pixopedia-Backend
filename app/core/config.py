# app/core/config.py (pydantic-settings example)
from pydantic import AnyUrl
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: AnyUrl        # or DATABASE_URL: str
    RAZORPAY_KEY_ID: str
    RAZORPAY_KEY_SECRET: str
    RAZORPAY_WEBHOOK_SECRET: str = ""
    APP_TITLE: str = "Pixopedia Razorpay Backend"
    APP_VERSION: str = "1.0.0"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

settings = Settings()
