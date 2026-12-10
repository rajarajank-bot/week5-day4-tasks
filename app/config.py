import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()

class Settings:
    def __init__(self):
        self.app_name: str = os.getenv("APP_NAME", "Yoho AI Backend")
        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
        self.model_name: str = os.getenv("MODEL_NAME", "gemini-3.5-flash-lite")
        raw_keys = os.getenv("API_KEYS", "user1_secret_key_123,user2_secret_key_456")
        self.api_keys: list[str] = [k.strip() for k in raw_keys.split(",") if k.strip()]

@lru_cache()
def get_settings() -> Settings:
    return Settings()
