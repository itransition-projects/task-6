from __future__ import annotations

import io
import subprocess
from pathlib import Path

from PIL import Image

from media_service.application.ports import LocalAssetPort
from media_service.domain.errors import RenderError
from media_service.domain.models import RenderedMedia, RenderPosterCommand, TrailerClipSpec
from media_service.infrastructure.rendering.ffmpeg_filters import build_video_grade_filter
from media_service.infrastructure.rendering.typography import (
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    FontRegistry,
    render_poster_overlay,
)


def format_subtitle(year: int, genres: tuple[str, ...], age_rating: str = "") -> str:
    parts = [str(year)]
    parts.extend(g.upper() for g in genres[:2] if g.strip())
    if age_rating.strip():
        parts.append(age_rating.strip().upper())
    return " • ".join(parts)


class PosterRenderer:
    """Implements PosterRendererPort using ffmpeg frame extraction + Pillow overlay."""

    def __init__(
        self,
        asset_store: LocalAssetPort,
        *,
        ffmpeg_bin: str = "ffmpeg",
        fonts: FontRegistry | None = None,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
    ) -> None:
        self._asset_store = asset_store
        self._ffmpeg_bin = ffmpeg_bin
        self._fonts = fonts or FontRegistry()
        self._width = width
        self._height = height

    def render_poster(self, command: RenderPosterCommand) -> RenderedMedia:
        clip_path = self._asset_store.get_local_path(command.primary_clip.clip_key)
        frame_bytes = self._extract_frame(clip_path, command.primary_clip)

        base = Image.open(io.BytesIO(frame_bytes)).convert("RGBA")
        if base.size != (self._width, self._height):
            base = base.resize((self._width, self._height), Image.Resampling.LANCZOS)

        overlay = render_poster_overlay(
            command.movie.title,
            subtitle=format_subtitle(command.movie.year, command.movie.genres, command.movie.age_rating),
            genres=command.movie.genres,
            width=self._width,
            height=self._height,
            fonts=self._fonts,
            style_seed=f"{command.movie.seed}:{command.movie.index}",
        )
        composited = Image.alpha_composite(base, overlay).convert("RGB")

        buffer = io.BytesIO()
        composited.save(buffer, format="JPEG", quality=90, optimize=True)
        return RenderedMedia(data=buffer.getvalue(), content_type="image/jpeg")

    def _extract_frame(self, clip_path: Path, clip: TrailerClipSpec) -> bytes:
        seek_seconds = max(0.0, clip.start_offset_seconds + 0.5)
        vf = build_video_grade_filter(clip, self._width, self._height)
        args = [
            self._ffmpeg_bin,
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{seek_seconds:.3f}",
            "-i",
            str(clip_path),
            "-frames:v",
            "1",
            "-vf",
            vf,
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "pipe:1",
        ]
        try:
            result = subprocess.run(args, capture_output=True, check=False, timeout=25)
        except subprocess.TimeoutExpired as exc:
            raise RenderError("ffmpeg poster extraction timed out") from exc
        if result.returncode != 0 or not result.stdout:
            stderr = result.stderr.decode("utf-8", errors="replace").strip()
            raise RenderError(f"ffmpeg poster extraction failed: {stderr or 'no output'}")
        return result.stdout
