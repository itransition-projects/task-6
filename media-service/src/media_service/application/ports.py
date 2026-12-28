from __future__ import annotations

from pathlib import Path
from typing import Protocol

from media_service.domain.models import (
    MediaCatalogSnapshot,
    RenderedFile,
    RenderedMedia,
    RenderPosterCommand,
    RenderTrailerCommand,
)


class LocalAssetPort(Protocol):
    def get_local_path(self, key: str) -> Path:
        """Ensure the asset exists locally (downloading if needed) and return its path."""
        ...


class AssetBytesPort(Protocol):
    def read_bytes(self, key: str) -> bytes:
        """Read raw asset bytes directly from storage."""
        ...


class AssetStorePort(LocalAssetPort, AssetBytesPort, Protocol):
    """Combined asset store contract for adapters providing both local files and raw bytes."""


class CatalogRepositoryPort(Protocol):
    def get_snapshot(self) -> MediaCatalogSnapshot:
        """Return a deterministically ordered snapshot of the media catalog."""
        ...


class PosterCachePort(Protocol):
    def get_poster(self, cache_key: str) -> bytes | None: ...

    def save_poster(self, cache_key: str, data: bytes) -> None: ...


class TrailerCachePort(Protocol):
    def get_trailer_path(self, cache_key: str) -> Path | None: ...

    def reserve_trailer_path(self, cache_key: str) -> Path: ...


class RenderCachePort(PosterCachePort, TrailerCachePort, Protocol):
    """Combined render cache contract for adapters caching both posters and trailers."""


class PosterRendererPort(Protocol):
    def render_poster(self, command: RenderPosterCommand) -> RenderedMedia: ...


class TrailerRendererPort(Protocol):
    def render_trailer(self, command: RenderTrailerCommand, output_path: Path) -> RenderedFile: ...
