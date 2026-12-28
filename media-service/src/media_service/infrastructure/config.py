from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MEDIA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    grpc_host: str = "0.0.0.0"
    grpc_port: int = 50051
    max_workers: int = 8

    cache_path: Path = Path("./cache")
    catalog_db_path: Path = Path("./assets/media_catalog.db")
    ffmpeg_bin: str = "ffmpeg"

    s3_service_url: str = "http://localhost:9000"
    s3_bucket: str = "task6-media"
    s3_access_key: str = "rustfsadmin"
    s3_secret_key: str = "rustfsadmin"
    s3_region: str = "us-east-1"
    s3_force_path_style: bool = True

    @property
    def assets_cache_dir(self) -> Path:
        return self.cache_path / "assets"

    @property
    def renders_cache_dir(self) -> Path:
        return self.cache_path / "renders"


settings = Settings()