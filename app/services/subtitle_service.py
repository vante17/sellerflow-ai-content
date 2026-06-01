from __future__ import annotations

from pathlib import Path
from app.models import ScriptResult


class SubtitleService:
    def create_srt(self, script: ScriptResult, output_path: Path) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        captions = script.captions or [script.narration]
        block_seconds = 3
        lines = []
        for idx, caption in enumerate(captions, start=1):
            start = (idx - 1) * block_seconds
            end = start + block_seconds
            lines.append(str(idx))
            lines.append(f"{self._time(start)} --> {self._time(end)}")
            lines.append(caption)
            lines.append("")
        output_path.write_text("\n".join(lines), encoding="utf-8")
        return output_path

    def _time(self, seconds: int) -> str:
        hh = seconds // 3600
        mm = (seconds % 3600) // 60
        ss = seconds % 60
        return f"{hh:02}:{mm:02}:{ss:02},000"
