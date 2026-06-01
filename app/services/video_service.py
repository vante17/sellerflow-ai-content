from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from app.config import settings
from app.models import Product, ScriptResult


class VideoService:
    def create_thumbnail(self, product: Product, image_path: Path, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        base = Image.open(image_path).convert("RGB").resize((settings.video_width, settings.video_height))
        overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        draw.rectangle((0, int(settings.video_height * 0.68), settings.video_width, settings.video_height), fill=(0, 0, 0, 180))
        try:
            title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 68)
            price_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 86)
        except OSError:
            title_font = ImageFont.load_default()
            price_font = ImageFont.load_default()
        draw.text((70, int(settings.video_height * 0.71)), product.title[:28], fill="white", font=title_font)
        draw.text((70, int(settings.video_height * 0.82)), f"{product.price} {product.currency}", fill="#ffdd55", font=price_font)
        Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB").save(output_path, quality=94)
        return output_path

    def create_video(self, image_path: Path, audio_path: Path, subtitle_path: Path, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if not shutil.which("ffmpeg"):
            raise RuntimeError("FFmpeg is required but was not found on PATH")

        vf = (
            f"scale={settings.video_width}:{settings.video_height}:force_original_aspect_ratio=increase,"
            f"crop={settings.video_width}:{settings.video_height},"
            "format=yuv420p"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(image_path),
            "-i",
            str(audio_path),
            "-t",
            str(settings.video_duration_seconds),
            "-vf",
            vf,
            "-r",
            str(settings.video_fps),
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            "-shortest",
            str(output_path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return output_path

    def create_metadata(self, product: Product, script: ScriptResult, video_path: Path, thumbnail_path: Path, output_path: Path) -> Path:
        payload = {
            "title": script.title,
            "description": script.narration,
            "hashtags": script.hashtags,
            "product_id": product.product_id,
            "product_url": product.product_url,
            "video_path": str(video_path),
            "thumbnail_path": str(thumbnail_path),
            "upload_targets": {
                "youtube": {"enabled": False, "todo": "Implement YouTube upload"},
                "tiktok": {"enabled": False, "todo": "Implement TikTok upload"},
                "instagram_reels": {"enabled": False, "todo": "Implement Instagram upload"},
                "naver_clip": {"enabled": False, "todo": "Implement Naver Clip upload"},
            },
        }
        output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return output_path
