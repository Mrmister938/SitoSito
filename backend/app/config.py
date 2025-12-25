from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App core
    APP_NAME: str = "AvixAI Backend"
    ENVIRONMENT: str = "development"
    PORT: int = 5050

    # Database (Neon / PostgreSQL)
    DATABASE_URL: str

    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_EXPIRE_MIN: int = 60 * 24       # 24 hours
    JWT_REFRESH_EXPIRE_MIN: int = 60 * 24 * 30 # 30 days

    # AI / Audio
    OPENAI_API_KEY: str
    DEEPGRAM_API_KEY: str | None = None

    # Twilio
    TWILIO_ACCOUNT_SID: str | None = None
    TWILIO_AUTH_TOKEN: str | None = None
    TWILIO_SMS_NUMBER: str | None = None

    # Storage (Firebase, Supabase, ecc.)
    SUPABASE_URL: str | None = None
    SUPABASE_KEY: str | None = None

    # Admin (per chiamate protette)
    ADMIN_API_KEY: str | None = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
