from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ModelVault"
    environment: str = "development"
    secret_key: str = "dev-change-me"
    access_token_minutes: int = 60 * 8

    database_url: str = "postgresql+psycopg://modelvault:modelvault@postgres:5432/modelvault"
    auto_create_schema: bool = True

    storage_backend: str = "s3"
    storage_bucket: str = "modelvault"
    storage_root: Path = Path(".modelvault/blobs")
    s3_endpoint_url: str = "http://minio:9000"
    s3_access_key_id: str = "modelvault"
    s3_secret_access_key: str = "modelvault-secret"
    s3_region_name: str = "us-east-1"

    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:8080"]

    model_config = SettingsConfigDict(env_file=".env", env_prefix="MODELVAULT_")


@lru_cache
def get_settings() -> Settings:
    return Settings()
