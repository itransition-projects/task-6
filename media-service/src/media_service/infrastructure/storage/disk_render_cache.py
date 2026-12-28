from __future__ import annotations

import hashlib
import uuid
from pathlib import Path


def _hash_key(cache_key: str) -> str:
    return hashlib.sha256(cache_key.encode("utf-8")).hexdigest()


def _has_content(path: Path) -> bool:
    try:
        return path.stat().st_size > 0
    except OSError:
        return False


class DiskRenderCache:
    """Implements RenderCachePort using hashed files inside cache/renders/."""

    def __init__(self, renders_dir: Path) -> None:
        self._posters_dir = renders_dir / "posters"
        self._trailers_dir = renders_dir / "trailers"
        self._posters_dir.mkdir(parents=True, exist_ok=True)
        self._trailers_dir.mkdir(parents=True, exist_ok=True)

    def _poster_path(self, cache_key: str) -> Path:
        return self._posters_dir / f"{_hash_key(cache_key)}.jpg"

    def _trailer_path(self, cache_key: str) -> Path:
        return self._trailers_dir / f"{_hash_key(cache_key)}.mp4"

    def get_poster(self, cache_key: str) -> bytes | None:
        path = self._poster_path(cache_key)
        if _has_content(path):
            return path.read_bytes()
        return None

    def save_poster(self, cache_key: str, data: bytes) -> None:
        path = self._poster_path(cache_key)
        tmp_path = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            tmp_path.write_bytes(data)
            tmp_path.replace(path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

    def get_trailer_path(self, cache_key: str) -> Path | None:
        path = self._trailer_path(cache_key)
        if _has_content(path):
            return path
        return None

    def reserve_trailer_path(self, cache_key: str) -> Path:
        return self._trailer_path(cache_key)
