from __future__ import annotations

import sqlite3
import threading
from collections import defaultdict
from pathlib import Path

from media_service.domain.errors import CatalogLoadError
from media_service.domain.models import (
    MediaAudioTrack,
    MediaCatalogSnapshot,
    MediaClip,
)


class SqliteCatalogRepository:
    """Implements CatalogRepositoryPort backed by a local SQLite lookup database."""

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._lock = threading.Lock()
        self._snapshot: MediaCatalogSnapshot | None = None

    def get_snapshot(self) -> MediaCatalogSnapshot:
        if self._snapshot is not None:
            return self._snapshot

        with self._lock:
            if self._snapshot is not None:
                return self._snapshot

            if not self._db_path.is_file():
                raise CatalogLoadError(f"Catalog database not found: {self._db_path}")

            try:
                snapshot = self._load_snapshot()
            except CatalogLoadError:
                raise
            except Exception as exc:
                raise CatalogLoadError(
                    f"Failed to load catalog database '{self._db_path}': {exc}"
                ) from exc

            self._snapshot = snapshot
            return snapshot

    def _load_snapshot(self) -> MediaCatalogSnapshot:
        uri = f"{self._db_path.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True)
        try:
            row = conn.execute("SELECT value FROM meta WHERE key = 'version'").fetchone()
            version = int(row[0]) if row is not None else 1

            clip_genres: dict[str, list[str]] = defaultdict(list)
            for clip_id, genre in conn.execute(
                "SELECT clip_id, genre FROM clip_genres ORDER BY clip_id, genre"
            ):
                clip_genres[str(clip_id)].append(str(genre))

            clips = tuple(
                MediaClip(
                    id=str(clip_id),
                    key=str(key),
                    theme=str(theme),
                    genres=tuple(clip_genres.get(str(clip_id), ())),
                    duration_seconds=float(duration_seconds),
                    width=int(width),
                    height=int(height),
                )
                for clip_id, key, theme, duration_seconds, width, height in conn.execute(
                    """
                    SELECT id, key, theme, duration_seconds, width, height
                    FROM clips
                    ORDER BY id
                    """
                )
            )

            track_genres: dict[str, list[str]] = defaultdict(list)
            for track_id, genre in conn.execute(
                "SELECT track_id, genre FROM audio_track_genres ORDER BY track_id, genre"
            ):
                track_genres[str(track_id)].append(str(genre))

            audio_tracks = tuple(
                MediaAudioTrack(
                    id=str(track_id),
                    key=str(key),
                    mood=str(mood),
                    title=str(title),
                    genres=tuple(track_genres.get(str(track_id), ())),
                    duration_seconds=float(duration_seconds),
                )
                for track_id, key, mood, title, duration_seconds in conn.execute(
                    """
                    SELECT id, key, mood, title, duration_seconds
                    FROM audio_tracks
                    ORDER BY id
                    """
                )
            )

            return MediaCatalogSnapshot(
                version=version,
                clips=clips,
                audio_tracks=audio_tracks,
            )
        finally:
            conn.close()
