from __future__ import annotations

import subprocess
from pathlib import Path
from app.config import settings


class TTSService:
    def create_voiceover(self, text: str, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if settings.openai_api_key:
            try:
                return self._openai_tts(text, output_path)
            except Exception:
                pass

        return self._silent_audio(output_path)

    def _openai_tts(self, text: str, output_path: Path) -> Path:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        with client.audio.speech.with_streaming_response.create(
            model=settings.openai_tts_model,
            voice=settings.openai_tts_voice,
            input=text,
        ) as response:
            response.stream_to_file(output_path)
        return output_path

    def _silent_audio(self, output_path: Path) -> Path:
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=channel_layout=stereo:sample_rate=44100",
            "-t",
            str(settings.video_duration_seconds),
            "-q:a",
            "9",
            "-acodec",
            "libmp3lame",
            str(output_path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return output_path
