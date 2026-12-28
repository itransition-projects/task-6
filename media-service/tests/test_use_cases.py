from pathlib import Path

import pytest

from media_service.application.use_cases import (
    GetCatalogUseCase,
    GetHealthUseCase,
    RenderPosterUseCase,
    RenderTrailerUseCase,
)
from media_service.domain import (
    CatalogLoadError,
    ColorCorrection,
    InvalidRenderRequestError,
    MediaAudioTrack,
    MediaCatalogSnapshot,
    MediaClip,
    MovieMetadata,
    RenderedFile,
    RenderedMedia,
    RenderPosterCommand,
    RenderTrailerCommand,
    TitleAnimation,
    TrailerClipSpec,
    TransitionType,
)


class FakeCatalogRepository:
    def __init__(self, snapshot: MediaCatalogSnapshot | None = None, error: Exception | None = None) -> None:
        self._snapshot = snapshot
        self._error = error

    def get_snapshot(self) -> MediaCatalogSnapshot:
        if self._error is not None:
            raise self._error
        assert self._snapshot is not None
        return self._snapshot


class FakeRenderCache:
    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.posters: dict[str, bytes] = {}
        self.trailers: dict[str, Path] = {}

    def get_poster(self, cache_key: str) -> bytes | None:
        return self.posters.get(cache_key)

    def save_poster(self, cache_key: str, data: bytes) -> None:
        self.posters[cache_key] = data

    def get_trailer_path(self, cache_key: str) -> Path | None:
        return self.trailers.get(cache_key)

    def reserve_trailer_path(self, cache_key: str) -> Path:
        return self.base_dir / f"{cache_key}.mp4"


class FakePosterRenderer:
    def __init__(self) -> None:
        self.calls = 0

    def render_poster(self, command: RenderPosterCommand) -> RenderedMedia:
        self.calls += 1
        return RenderedMedia(data=f"poster:{command.movie.title}".encode(), content_type="image/jpeg")


class FakeTrailerRenderer:
    def __init__(self) -> None:
        self.calls = 0

    def render_trailer(self, command: RenderTrailerCommand, output_path: Path) -> RenderedFile:
        self.calls += 1
        output_path.write_bytes(b"fake-mp4")
        return RenderedFile(path=output_path, content_type="video/mp4")


def _sample_movie(cache_key: str = "ru-RU:42:1") -> MovieMetadata:
    return MovieMetadata(
        cache_key=cache_key,
        locale="ru-RU",
        seed="42",
        index=1,
        title="Тестовый фильм",
        year=2026,
        genres=("action", "thriller"),
        tagline="В ЭТОМ МАРТЕ",
        featured_actor="Иван Иванов",
    )


def _sample_clip(clip_key: str = "clips/action/sample.mp4") -> TrailerClipSpec:
    return TrailerClipSpec(
        clip_id="action_sample_1",
        clip_key=clip_key,
        start_offset_seconds=0.0,
        duration_seconds=3.0,
        playback_speed=1.0,
        zoom=1.05,
        color_correction=ColorCorrection(brightness=0.0, contrast=1.1, saturation=1.0),
    )


def _sample_snapshot() -> MediaCatalogSnapshot:
    return MediaCatalogSnapshot(
        version=1,
        clips=(
            MediaClip(
                id="c1",
                key="clips/action/c1.mp4",
                theme="action",
                genres=("action",),
                duration_seconds=4.0,
                width=854,
                height=480,
            ),
        ),
        audio_tracks=(
            MediaAudioTrack(
                id="a1",
                key="audio/action/a1.mp3",
                mood="action",
                title="Drive",
                genres=("action",),
                duration_seconds=12.0,
            ),
        ),
    )


def test_get_health_returns_ok_with_counts() -> None:
    use_case = GetHealthUseCase(FakeCatalogRepository(snapshot=_sample_snapshot()))

    status = use_case.execute()

    assert status.status == "ok"
    assert status.clip_count == 1
    assert status.audio_track_count == 1


def test_get_health_returns_degraded_when_catalog_fails() -> None:
    use_case = GetHealthUseCase(FakeCatalogRepository(error=CatalogLoadError("S3 offline")))

    status = use_case.execute()

    assert status.status == "degraded: S3 offline"
    assert status.clip_count == 0
    assert status.audio_track_count == 0


def test_get_catalog_returns_snapshot() -> None:
    snapshot = _sample_snapshot()
    use_case = GetCatalogUseCase(FakeCatalogRepository(snapshot=snapshot))

    assert use_case.execute() == snapshot


def test_render_poster_caches_result(tmp_path: Path) -> None:
    cache = FakeRenderCache(tmp_path)
    renderer = FakePosterRenderer()
    use_case = RenderPosterUseCase(cache=cache, renderer=renderer)
    command = RenderPosterCommand(movie=_sample_movie(), primary_clip=_sample_clip())

    first = use_case.execute(command)
    second = use_case.execute(command)

    assert first == second
    assert first.content_type == "image/jpeg"
    assert renderer.calls == 1


@pytest.mark.parametrize(
    ("cache_key", "clip_key"),
    [
        ("", "clips/action/c1.mp4"),
        ("   ", "clips/action/c1.mp4"),
        ("key-1", ""),
    ],
)
def test_render_poster_validates_request(tmp_path: Path, cache_key: str, clip_key: str) -> None:
    use_case = RenderPosterUseCase(cache=FakeRenderCache(tmp_path), renderer=FakePosterRenderer())
    command = RenderPosterCommand(movie=_sample_movie(cache_key), primary_clip=_sample_clip(clip_key))

    with pytest.raises(InvalidRenderRequestError):
        use_case.execute(command)


def test_render_trailer_uses_cache_hit(tmp_path: Path) -> None:
    cache = FakeRenderCache(tmp_path)
    cached_file = tmp_path / "cached.mp4"
    cached_file.write_bytes(b"cached")
    cache.trailers["ru-RU:42:1"] = cached_file
    renderer = FakeTrailerRenderer()
    use_case = RenderTrailerUseCase(cache=cache, renderer=renderer)
    command = RenderTrailerCommand(
        movie=_sample_movie(),
        duration_seconds=8.0,
        title_animation=TitleAnimation.FADE_ZOOM,
        transition_type=TransitionType.FADE,
        audio_track_id="a1",
        audio_track_key="audio/action/a1.mp3",
        clips=(_sample_clip(),),
    )

    result = use_case.execute(command)

    assert result.path == cached_file
    assert result.content_type == "video/mp4"
    assert renderer.calls == 0


def test_render_trailer_renders_to_reserved_path_on_miss(tmp_path: Path) -> None:
    cache = FakeRenderCache(tmp_path)
    renderer = FakeTrailerRenderer()
    use_case = RenderTrailerUseCase(cache=cache, renderer=renderer)
    command = RenderTrailerCommand(
        movie=_sample_movie("cache-miss"),
        duration_seconds=8.0,
        title_animation=TitleAnimation.SLIDE_UP,
        transition_type=TransitionType.WIPE_LEFT,
        audio_track_id=None,
        audio_track_key=None,
        clips=(_sample_clip(),),
    )

    result = use_case.execute(command)

    assert result.path == tmp_path / "cache-miss.mp4"
    assert result.path.read_bytes() == b"fake-mp4"
    assert renderer.calls == 1


@pytest.mark.parametrize(
    ("cache_key", "duration", "clips"),
    [
        ("", 8.0, (_sample_clip(),)),
        ("k", 0.0, (_sample_clip(),)),
        ("k", -2.0, (_sample_clip(),)),
        ("k", 8.0, ()),
        ("k", 8.0, (_sample_clip(""),)),
    ],
)
def test_render_trailer_validates_request(
    tmp_path: Path,
    cache_key: str,
    duration: float,
    clips: tuple[TrailerClipSpec, ...],
) -> None:
    use_case = RenderTrailerUseCase(cache=FakeRenderCache(tmp_path), renderer=FakeTrailerRenderer())
    command = RenderTrailerCommand(
        movie=_sample_movie(cache_key),
        duration_seconds=duration,
        title_animation=TitleAnimation.GLITCH,
        transition_type=TransitionType.DISSOLVE,
        audio_track_id=None,
        audio_track_key=None,
        clips=clips,
    )

    with pytest.raises(InvalidRenderRequestError):
        use_case.execute(command)
