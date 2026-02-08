"""
VibeScript Director - Configuration Module
Centralized settings management using Pydantic Settings.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # === Server Configuration ===
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # === Database ===
    database_url: str = "sqlite+aiosqlite:///./data/vibescript.db"

    # === Paths ===
    models_dir: Path = Path("./models")
    cache_dir: Path = Path("./cache")
    hf_home: Path = Path("./models/hf_cache")

    # === LLM Configuration (Groq Cloud) ===
    groq_api_key: str | None = None
    groq_model: str = "llama-3.1-8b-instant"

    # === Image Generation (GPU) ===
    image_model_id: str = "stabilityai/sdxl-turbo"
    image_device: str = "cuda"
    image_steps: int = 4
    image_width: int = 512
    image_height: int = 768

    # === TTS Global (CPU) ===
    tts_global_model_id: str = "fishaudio/fish-speech-1.5"
    tts_device: str = "cpu"

    # === TTS Indic (CPU) ===
    tts_indic_model_id: str = "ai4bharat/indic-parler-tts-pretrained"

    # === BGM (CPU) ===
    bgm_model_id: str = "facebook/audio-magnet-small"
    bgm_device: str = "cpu"

    # === Generation Settings ===
    audio_sample_rate: int = 22050
    prefetch_pages: int = 3

    def ensure_directories(self) -> None:
        """Create required directories if they don't exist."""
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        (self.cache_dir / "images").mkdir(exist_ok=True)
        (self.cache_dir / "audio").mkdir(exist_ok=True)
        self.hf_home.mkdir(parents=True, exist_ok=True)
        Path("./data").mkdir(exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    settings = Settings()
    settings.ensure_directories()
    return settings
