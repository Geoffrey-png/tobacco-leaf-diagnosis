from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings


PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = PROJECT_ROOT / "backend"


class Settings(BaseSettings):
    app_name: str = "烟叶病虫害检测系统"
    api_prefix: str = "/api"
    database_url: str = f"sqlite:///{(BACKEND_ROOT / 'app.db').as_posix()}"
    upload_dir: Path = PROJECT_ROOT / "uploads"
    output_dir: Path = PROJECT_ROOT / "outputs"
    model_dir: Path = PROJECT_ROOT / "models"
    model_weights_path: Path = PROJECT_ROOT / "models" / "best.pt"
    detection_confidence: float = 0.15
    allowed_image_types: set[str] = {"image/jpeg", "image/png", "image/webp", "image/bmp"}
    max_upload_mb: int = 20
    cors_origins: list[str] = ["*"]
    base_url: str = ""  # e.g. "https://your-domain.com" — prefix for image URLs returned to mini-program


@lru_cache
def get_settings() -> Settings:
    return Settings()
