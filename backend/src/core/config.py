from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "dev"
    llm_provider: str = "groq"  # "groq" | "mock"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    max_debate_rounds: int = 2
    cors_origins: list[str] = ["http://localhost:5173"]

    # Phase 1: Persistence & Idempotency
    checkpointer_backend: str = "memory"  # "postgres" | "memory"
    database_url: str = "postgresql://agilepilot:agilepilot_dev@localhost:5432/agilepilot"
    redis_url: str = "redis://localhost:6379/0"
    idempotency_ttl_seconds: int = 86400

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    jwt_secret_key: str = "change-me-in-production-use-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    # Phase 3: Multi-Model Routing & Rate Limiting
    groq_reasoning_model: str = "llama-3.3-70b-versatile"   # PM decomposer & poker debate
    groq_fast_model: str = "llama-3.1-8b-instant"          # Specialist reviewers (QA/Security/UX)
    groq_fallback_model: str = "gemma2-9b-it"              # Secondary fallback model
    rate_limiter_backend: str = "memory"                   # "redis" | "memory"
    groq_rpm_limit: int = 25                               # Stay slightly below Groq's 30 RPM free limit
    groq_tpm_limit: int = 12000                            # Estimated tokens/min budget