from functools import lru_cache
from pathlib import Path
import os
from dotenv import load_dotenv
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]

# Load .env from repo root if present; does not override existing OS env vars
load_dotenv(ROOT_DIR / ".env")


class Settings(BaseModel):
    app_env: str = os.getenv("APP_ENV", "development")
    backend_host: str = os.getenv("BACKEND_HOST", "127.0.0.1")
    backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
    cors_origins: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]
    upload_dir: Path = BACKEND_DIR / os.getenv("UPLOAD_DIR", "uploads")

    transcriber_provider: str = os.getenv("TRANSCRIBER_PROVIDER", "mock").lower()
    recipe_model_provider: str = os.getenv("RECIPE_MODEL_PROVIDER", "mock").lower()

    aws_region: str = os.getenv("AWS_REGION", "ap-south-1")
    aws_s3_bucket: str = os.getenv("AWS_S3_BUCKET", "")
    bedrock_model_id: str = os.getenv(
        "BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0"
    )

    local_model_endpoint: str = os.getenv(
        "LOCAL_MODEL_ENDPOINT", "http://localhost:11434"
    )
    local_model_name: str = os.getenv("LOCAL_MODEL_NAME", "llama3.2")


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    return settings
