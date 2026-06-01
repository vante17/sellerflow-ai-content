from pathlib import Path

from app.pipeline import ShortsPipeline
from app import config
from app.services.ai_service import AIService
from app.services.aliexpress_client import AliExpressClient
from app.services.image_service import ImageService
from app.services.subtitle_service import SubtitleService
from app.services.tts_service import TTSService
from app.services.video_service import VideoService
from app.api.aliexpress_client import AliExpressApiError


def test_product_id_input_and_aliexpress_response():
    config.settings.aliexpress_use_mock = True
    product = AliExpressClient().get_product("1005000000000000")
    assert product.product_id == "1005000000000000"
    assert product.title


def test_missing_aliexpress_keys_fail_loudly():
    config.settings.aliexpress_use_mock = False
    config.settings.aliexpress_mock_fallback = False
    config.settings.aliexpress_app_key = ""
    config.settings.aliexpress_app_secret = ""
    try:
        AliExpressClient().get_product("1005000000000000")
    except AliExpressApiError as exc:
        assert "Missing AliExpress Affiliate API credentials" in str(exc)
    else:
        raise AssertionError("Expected missing credential error")


def test_aliexpress_signature_is_uppercase_sha256():
    config.settings.aliexpress_app_secret = "secret"
    signature = AliExpressClient()._sign(
        {
            "method": "aliexpress.affiliate.productdetail.get",
            "app_key": "key",
            "timestamp": "2026-06-01 00:00:00",
            "sign_method": "sha256",
        }
    )
    assert len(signature) == 64
    assert signature == signature.upper()


def test_image_download_or_placeholder(tmp_path):
    config.settings.aliexpress_use_mock = True
    product = AliExpressClient().get_product("1005000000000000")
    paths = ImageService().download_images(product, tmp_path)
    assert paths
    assert paths[0].exists()


def test_ai_analysis_and_script_generation():
    config.settings.aliexpress_use_mock = True
    product = AliExpressClient().get_product("1005000000000000")
    ai = AIService()
    analysis = ai.analyze_product(product)
    script = ai.generate_script(product, analysis)
    assert analysis.hook
    assert script.narration
    assert script.captions


def test_tts_subtitle_thumbnail_and_video_generation(tmp_path):
    config.settings.aliexpress_use_mock = True
    product = AliExpressClient().get_product("1005000000000000")
    image = ImageService().download_images(product, tmp_path)[0]
    ai = AIService()
    script = ai.generate_script(product, ai.analyze_product(product))

    audio = TTSService().create_voiceover(script.narration, tmp_path / "voiceover.mp3")
    subtitles = SubtitleService().create_srt(script, tmp_path / "subtitles.srt")
    thumbnail = VideoService().create_thumbnail(product, image, tmp_path / "thumbnail.jpg")
    video = VideoService().create_video(image, audio, subtitles, tmp_path / "video.mp4")

    assert audio.exists()
    assert subtitles.exists()
    assert thumbnail.exists()
    assert video.exists()
    assert video.stat().st_size > 0


def test_full_pipeline_creates_expected_outputs(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))

    config.settings.output_dir = tmp_path
    config.settings.aliexpress_use_mock = True
    result = ShortsPipeline().run_for_value("https://www.aliexpress.com/item/1005000000000000.html")

    assert result.success is True
    assert result.video_path.exists()
    assert result.thumbnail_path.exists()
    assert result.metadata_path.exists()
