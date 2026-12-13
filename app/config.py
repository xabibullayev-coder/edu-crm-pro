from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "EduCRM Pro"
    SECRET_KEY: str = "super-secret-jwt-key-change-in-production-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    DATABASE_URL: str = "sqlite:///./educrm.db"
    GEMINI_API_KEY: str = ""
    TELEGRAM_BOT_TOKEN: str = ""

    class Config:
        env_file = ".env"


settings = Settings()