from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env.dev", env_file_encoding="utf-8", extra="ignore"
    )

    # App
    secret_key: str = "dev-secret"
    app_name: str = "invoice-forge-ai"
    environment: str = "development"
    frontend_url: Optional[str] = "http://localhost:5174"

    # Database
    database_url: str
    alembic_database_url: Optional[str] = None

    # LiteLLM proxy
    litellm_proxy_url: str
    litellm_api_key: str
    litellm_user_id: Optional[str] = None
    llm_model: str = "gpt-4o"
    vision_model: str = "gpt-4o"

    # Uploads
    upload_dir: str = "./uploads"
    max_upload_mb: int = 20

    # OCR
    tesseract_cmd: Optional[str] = None
    poppler_path: Optional[str] = None

    # Correction loop
    max_correction_attempts: int = 2


settings = Settings()
