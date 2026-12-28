import json
from pathlib import Path

from media_service.domain import (
    ColorCorrection,
    MovieMetadata,
    RenderPosterCommand,
    RenderTrailerCommand,
    TitleAnimation,
    TrailerClipSpec,
    TransitionType,
)
from media_service.infrastructure.rendering.ffmpeg_trailer import FfmpegTrailerRenderer
from media_service.infrastructure.rendering.poster_renderer import PosterRenderer


class LocalPoolStore:
    def __init__(self, pool_dir: Path) -> None:
        self._pool_dir = pool_dir

    def get_local_path(self, key: str) -> Path:
        return self._pool_dir / key


def main() -> None:
    pool_dir = Path("../media-fetcher/media-pool")
    catalog = json.loads((pool_dir / "media-catalog.json").read_text(encoding="utf-8"))
    clips = [c for c in catalog["clips"] if "action" in c["genres"]][:3]
    track = next(t for t in catalog["audioTracks"] if "action" in t["genres"])

    store = LocalPoolStore(pool_dir)
    out_dir = Path("cache/preview")
    out_dir.mkdir(parents=True, exist_ok=True)

    movie = MovieMetadata(
        cache_key="preview-ru-1",
        locale="ru-RU",
        seed="1234567890",
        index=1,
        title="НОЧНОЙ ГОРИЗОНТ",
        year=2026,
        genres=("action", "thriller"),
        tagline="В ЭТОМ МАРТЕ",
        featured_actor="ИВАН ИВАНОВ",
    )
    clip_specs = tuple(
        TrailerClipSpec(
            clip_id=c["id"],
            clip_key=c["key"],
            start_offset_seconds=0.2,
            duration_seconds=2.5,
            playback_speed=1.0,
            zoom=1.06,
            color_correction=ColorCorrection(brightness=0.0, contrast=1.12, saturation=1.08),
        )
        for c in clips
    )

    poster_renderer = PosterRenderer(store)
    poster = poster_renderer.render_poster(
        RenderPosterCommand(movie=movie, primary_clip=clip_specs[0])
    )
    poster_path = out_dir / "preview_poster.jpg"
    poster_path.write_bytes(poster.data)

    trailer_renderer = FfmpegTrailerRenderer(store)
    trailer_path = out_dir / "preview_trailer.mp4"
    trailer_renderer.render_trailer(
        RenderTrailerCommand(
            movie=movie,
            duration_seconds=8.0,
            title_animation=TitleAnimation.FADE_ZOOM,
            transition_type=TransitionType.FADE,
            audio_track_id=track["id"],
            audio_track_key=track["key"],
            clips=clip_specs,
        ),
        trailer_path,
    )
    print(f"Saved: {poster_path.resolve()}")
    print(f"Saved: {trailer_path.resolve()}")


if __name__ == "__main__":
    main()
