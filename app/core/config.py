from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Personal Operating System"
    DATABASE_URL: str = "mysql+pymysql://posuser:pos_pass_123@localhost:3306/personal_os?charset=utf8mb4"
    SECRET_KEY: str = "super-secret-jwt-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    # Đăng nhập bằng Google (OAuth 2.0)
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/auth/google/callback"
    FRONTEND_URL: str = "http://localhost:8501"

    # Chọn nhà cung cấp AI: "groq" (miễn phí, nhanh) hoặc "gemini"
    AI_PROVIDER: str = "groq"
    GROQ_API_KEY: str = ""
    GROQ_MODEL_TEXT: str = "llama-3.3-70b-versatile"
    GROQ_MODEL_VISION: str = "meta-llama/llama-4-scout-17b-16e-instruct"


    # Ngưỡng AI Vision & giới hạn upload
    EVIDENCE_CONFIDENCE_ACCEPT: float = 0.8
    EVIDENCE_CONFIDENCE_REVIEW: float = 0.5
    MAX_UPLOAD_SIZE_MB: int = 5

    @property
    def GEMINI_API_KEY(self) -> str:
        return self.GROQ_API_KEY

    @property
    def GEMINI_MODEL_TEXT(self) -> str:
        return self.GROQ_MODEL_TEXT

    @property
    def GEMINI_MODEL_VISION(self) -> str:
        return self.GROQ_MODEL_VISION

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()