from pathlib import Path
from typing import Any
from pydantic import BaseModel, HttpUrl


class Product(BaseModel):
    product_id: str
    title: str
    product_url: str
    affiliate_url: str | None = None
    price: str = ""
    currency: str = "USD"
    rating: float | None = None
    image_urls: list[str] = []
    raw: dict[str, Any] = {}


class AnalysisResult(BaseModel):
    hook: str
    benefits: list[str]
    target_audience: str
    selling_angle: str


class ScriptResult(BaseModel):
    title: str
    narration: str
    captions: list[str]
    hashtags: list[str]


class ProcessResult(BaseModel):
    product_id: str
    success: bool
    output_dir: Path
    video_path: Path
    thumbnail_path: Path
    metadata_path: Path
    message: str
