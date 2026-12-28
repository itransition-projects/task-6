from __future__ import annotations

import io
import sqlite3
from pathlib import Path

import pytest
from botocore.exceptions import ClientError

from media_service.domain.errors import AssetNotFoundError, CatalogLoadError
from media_service.infrastructure.catalog.sqlite_catalog_repo import SqliteCatalogRepository
from media_service.infrastructure.config import Settings
from media_service.infrastructure.storage.disk_render_cache import DiskRenderCache
from media_service.infrastructure.storage.s3_asset_store import S3AssetStore


class FakeS3Client:
    def __init__(self, objects: dict[str, bytes]) -> None:
        self.objects = objects
        self.download_calls = 0

    def download_file(self, bucket: str, key: str, filename: str) -> None:
        self.download_calls += 1
        if key not in self.objects:
            raise ClientError(
                {"Error": {"Code": "NoSuchKey", "Message": "Not found"}},
                "GetObject",
            )
        Path(filename).write_bytes(self.objects[key])

    def get_object(self, Bucket: str, Key: str) -> dict[str, io.BytesIO]:
        if Key not in self.objects:
            raise ClientError(
                {"Error": {"Code": "404", "Message": "Not found"}},
                "GetObject",
            )
        return {"Body": io.BytesIO(self.objects[Key])}


def _create_sample_catalog_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE clips (
                id TEXT PRIMARY KEY,
                key TEXT NOT NULL,
                theme TEXT NOT NULL,
                duration_seconds REAL NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL
            );
            CREATE TABLE clip_genres (
                clip_id TEXT NOT NULL,
                genre TEXT NOT NULL,
                PRIMARY KEY (clip_id, genre)
            );
            CREATE TABLE audio_tracks (
                id TEXT PRIMARY KEY,
                key TEXT NOT NULL,
                mood TEXT NOT NULL,
                title TEXT NOT NULL,
                duration_seconds REAL NOT NULL
            );
            CREATE TABLE audio_track_genres (
                track_id TEXT NOT NULL,
                genre TEXT NOT NULL,
                PRIMARY KEY (track_id, genre)
            );
            """
        )
        conn.execute("INSERT INTO meta (key, value) VALUES ('version', '1')")
        conn.execute(
            "INSERT INTO clips VALUES ('b', 'clips/b.mp4', 'thriller', 4.0, 854, 480)"
        )
        conn.execute(
            "INSERT INTO clips VALUES ('a', 'clips/a.mp4', 'drama', 4.0, 854, 480)"
        )
        conn.executemany(
            "INSERT INTO clip_genres VALUES (?, ?)",
            [("b", "thriller"), ("b", "action"), ("a", "drama")],
        )
        conn.execute(
            "INSERT INTO audio_tracks VALUES ('t2', 'audio/t2.mp3', 'epic', 'Epic', 12.0)"
        )
        conn.execute(
            "INSERT INTO audio_tracks VALUES ('t1', 'audio/t1.mp3', 'dark', 'Dark', 12.0)"
        )
        conn.executemany(
            "INSERT INTO audio_track_genres VALUES (?, ?)",
            [("t2", "sci-fi"), ("t1", "horror")],
        )
        conn.commit()
    finally:
        conn.close()


def test_s3_asset_store_downloads_once_and_caches(tmp_path: Path) -> None:
    fake_client = FakeS3Client({"clips/action/c1.mp4": b"video-bytes"})
    store = S3AssetStore(Settings(cache_path=tmp_path), client=fake_client)

    first = store.get_local_path("/clips/action/c1.mp4")
    second = store.get_local_path("clips/action/c1.mp4")

    assert first == second
    assert first.read_bytes() == b"video-bytes"
    assert fake_client.download_calls == 1


def test_s3_asset_store_raises_not_found(tmp_path: Path) -> None:
    store = S3AssetStore(Settings(cache_path=tmp_path), client=FakeS3Client({}))

    with pytest.raises(AssetNotFoundError):
        store.get_local_path("clips/missing.mp4")

    with pytest.raises(AssetNotFoundError):
        store.read_bytes("clips/missing.mp4")


def test_sqlite_catalog_repository_sorts_deterministically_and_caches(tmp_path: Path) -> None:
    db_path = tmp_path / "media_catalog.db"
    _create_sample_catalog_db(db_path)
    repo = SqliteCatalogRepository(db_path)

    first = repo.get_snapshot()
    second = repo.get_snapshot()

    assert first is second
    assert first.version == 1
    assert [c.id for c in first.clips] == ["a", "b"]
    assert first.clips[1].genres == ("action", "thriller")
    assert [t.id for t in first.audio_tracks] == ["t1", "t2"]
    assert first.audio_tracks[0].genres == ("horror",)


def test_sqlite_catalog_repository_raises_when_db_missing(tmp_path: Path) -> None:
    repo = SqliteCatalogRepository(tmp_path / "missing.db")

    with pytest.raises(CatalogLoadError):
        repo.get_snapshot()


def test_disk_render_cache_poster_and_trailer(tmp_path: Path) -> None:
    cache = DiskRenderCache(tmp_path / "renders")
    key = "ru-RU:999999:1"

    assert cache.get_poster(key) is None
    cache.save_poster(key, b"jpeg-data")
    assert cache.get_poster(key) == b"jpeg-data"

    assert cache.get_trailer_path(key) is None
    target = cache.reserve_trailer_path(key)
    target.write_bytes(b"mp4-data")
    assert cache.get_trailer_path(key) == target
