from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    STUDENT_ID: str = "BSAI23028"
    DATABASE_URL: str = "sqlite:///./studysync.db"
    LLM_API_URL: str = "https://api.openai.com/v1/chat/completions"
    LLM_TIMEOUT: float = 10.0
    CB_FAILURE_THRESHOLD: int = 3
    CB_RECOVERY_TIMEOUT: float = 30.0

    class Config:
        env_file = ".env"


settings = Settings()
