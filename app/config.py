import os
from pathlib import Path
from pydantic import BaseModel, Field


class Settings(BaseModel):
    app_env: str = "development"
    output_dir: Path = Path("output")
    data_dir: Path = Path("data")

    aliexpress_app_key: str = ""
    aliexpress_app_secret: str = ""
    aliexpress_tracking_id: str = ""
    aliexpress_api_base_url: str = "https://api-sg.aliexpress.com/sync"
    aliexpress_target_language: str = "EN"
    aliexpress_target_currency: str = "USD"
    aliexpress_ship_to_country: str = "US"
    aliexpress_use_mock: bool = False
    aliexpress_prefer_library: bool = True
    aliexpress_mock_fallback: bool = False

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_tts_model: str = "gpt-4o-mini-tts"
    openai_tts_voice: str = "alloy"

    video_width: int = Field(default=1080, ge=320)
    video_height: int = Field(default=1920, ge=320)
    video_fps: int = Field(default=30, ge=1)
    video_duration_seconds: int = Field(default=18, ge=5)


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _int_env(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return int(value)


settings = Settings(
    app_env=os.getenv("APP_ENV", "development"),
    output_dir=Path(os.getenv("OUTPUT_DIR", "output")),
    data_dir=Path(os.getenv("DATA_DIR", "data")),
    aliexpress_app_key=os.getenv("ALIEXPRESS_APP_KEY", ""),
    aliexpress_app_secret=os.getenv("ALIEXPRESS_APP_SECRET", ""),
    aliexpress_tracking_id=os.getenv("ALIEXPRESS_TRACKING_ID", ""),
    aliexpress_api_base_url=os.getenv("ALIEXPRESS_API_BASE_URL", "https://api-sg.aliexpress.com/sync"),
    aliexpress_target_language=os.getenv("ALIEXPRESS_TARGET_LANGUAGE", "EN"),
    aliexpress_target_currency=os.getenv("ALIEXPRESS_TARGET_CURRENCY", "USD"),
    aliexpress_ship_to_country=os.getenv("ALIEXPRESS_SHIP_TO_COUNTRY", "US"),
    aliexpress_use_mock=_bool_env("ALIEXPRESS_USE_MOCK", False),
    aliexpress_prefer_library=_bool_env("ALIEXPRESS_PREFER_LIBRARY", True),
    aliexpress_mock_fallback=_bool_env("ALIEXPRESS_MOCK_FALLBACK", False),
    openai_api_key=os.getenv("OPENAI_API_KEY", ""),
    openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    openai_tts_model=os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
    openai_tts_voice=os.getenv("OPENAI_TTS_VOICE", "alloy"),
    video_width=_int_env("VIDEO_WIDTH", 1080),
    video_height=_int_env("VIDEO_HEIGHT", 1920),
    video_fps=_int_env("VIDEO_FPS", 30),
    video_duration_seconds=_int_env("VIDEO_DURATION_SECONDS", 18),
)
