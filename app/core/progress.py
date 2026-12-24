"""Persistência de progresso de reprodução (filmes e episódios) para 'Continuar assistindo'."""
from __future__ import annotations

import time
from pathlib import Path

from app.core.config import CONFIG_DIR, load_json, save_json

PROGRESS_FILE = CONFIG_DIR / "progress.json"


class ProgressStore:
    """Guarda posição (ms), duração (ms) e último episódio assistido por mídia."""

    def __init__(self, path: Path = PROGRESS_FILE):
        self.path = path
        self._data: dict = load_json(self.path, {"files": {}, "media": {}})
        self._data.setdefault("files", {})
        self._data.setdefault("media", {})

    def save(self) -> None:
        save_json(self.path, self._data)

    def update(self, media_key: str, file_path: str, ep_index: int, pos_ms: int, dur_ms: int) -> None:
        if dur_ms <= 0:
            return
        now = time.time()
        ratio = max(0.0, min(1.0, pos_ms / dur_ms))
        finished = ratio >= 0.92
        self._data["files"][file_path] = {
            "pos": 0 if finished else int(pos_ms),
            "dur": int(dur_ms),
            "ratio": 1.0 if finished else round(ratio, 4),
            "finished": finished,
            "updated": now,
        }
        self._data["media"][media_key] = {
            "file": file_path,
            "index": int(ep_index),
            "ratio": 1.0 if finished else round(ratio, 4),
            "finished": finished,
            "updated": now,
        }
        self.save()

    def get_file(self, file_path: str) -> dict | None:
        return self._data["files"].get(file_path)

    def resume_position(self, file_path: str) -> int:
        info = self.get_file(file_path)
        if not info or info.get("finished"):
            return 0
        pos = int(info.get("pos", 0))
        dur = int(info.get("dur", 0))
        if dur > 0 and 0.02 <= (pos / dur) < 0.92:
            return pos
        return 0

    def get_media(self, media_key: str) -> dict | None:
        return self._data["media"].get(media_key)

    def media_ratio(self, media_key: str) -> float:
        info = self.get_media(media_key)
        if not info or info.get("finished"):
            return 0.0
        r = float(info.get("ratio", 0.0))
        return r if 0.01 < r < 0.92 else 0.0

    def continue_watching_keys(self) -> list[str]:
        entries = []
        for k, info in self._data["media"].items():
            r = float(info.get("ratio", 0.0))
            if not info.get("finished") and 0.01 < r < 0.92:
                entries.append((float(info.get("updated", 0.0)), k))
        entries.sort(reverse=True)
        return [k for _, k in entries]
