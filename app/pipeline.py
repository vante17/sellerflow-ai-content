from __future__ import annotations

import json
from pathlib import Path
from app.config import settings
from app.models import ProcessResult
from app.services.ai_service import AIService
from app.api.aliexpress_client import AliExpressClient
from app.services.image_service import ImageService
from app.services.subtitle_service import SubtitleService
from app.services.tts_service import TTSService
from app.services.video_service import VideoService
from app.utils.ids import extract_product_id


class ShortsPipeline:
    def __init__(self) -> None:
        self.aliexpress = AliExpressClient()
        self.images = ImageService()
        self.ai = AIService()
        self.tts = TTSService()
        self.subtitles = SubtitleService()
        self.video = VideoService()

    def run_for_value(self, value: str) -> ProcessResult:
        product_id = extract_product_id(value)
        output_dir = Path(settings.output_dir) / product_id
        output_dir.mkdir(parents=True, exist_ok=True)

        product = self.aliexpress.get_product(product_id)
        image_paths = self.images.download_images(product, output_dir)
        analysis = self.ai.analyze_product(product)
        script = self.ai.generate_script(product, analysis)

        voice_path = self.tts.create_voiceover(script.narration, output_dir / "voiceover.mp3")
        subtitle_path = self.subtitles.create_srt(script, output_dir / "subtitles.srt")
        thumbnail_path = self.video.create_thumbnail(product, image_paths[0], output_dir / "thumbnail.jpg")
        video_path = self.video.create_video(image_paths[0], voice_path, subtitle_path, output_dir / "video.mp4")
        metadata_path = self.video.create_metadata(product, script, video_path, thumbnail_path, output_dir / "upload_metadata.json")

        self._write_debug_files(output_dir, product, analysis, script)
        return ProcessResult(
            product_id=product_id,
            success=True,
            output_dir=output_dir,
            video_path=video_path,
            thumbnail_path=thumbnail_path,
            metadata_path=metadata_path,
            message="Shorts video package created successfully",
        )

    def _write_debug_files(self, output_dir: Path, product, analysis, script) -> None:
        (output_dir / "product.json").write_text(product.model_dump_json(indent=2), encoding="utf-8")
        (output_dir / "analysis.json").write_text(analysis.model_dump_json(indent=2), encoding="utf-8")
        (output_dir / "script.json").write_text(script.model_dump_json(indent=2), encoding="utf-8")
