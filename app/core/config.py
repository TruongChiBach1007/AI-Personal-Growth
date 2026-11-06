from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Personal Operating System"
    DATABASE_URL: str = "sqlite:///./personal_os_dev.db"
    SECRET_KEY: str = "super-secret-jwt-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL_TEXT: str = "gemini-2.5-flash"
    GEMINI_MODEL_VISION: str = "gemini-2.5-flash"

    EVIDENCE_CONFIDENCE_ACCEPT: float = 0.8
    EVIDENCE_CONFIDENCE_REVIEW: float = 0.5
    MAX_UPLOAD_SIZE_MB: int = 5
    RATE_LIMIT_AI_PER_MINUTE: int = 10

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
