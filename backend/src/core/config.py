from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "dev"
    llm_provider: str = "groq"  # "groq" | "mock"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    max_debate_rounds: int = 2
    cors_origins: list[str] = ["http://localhost:5173"]

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")