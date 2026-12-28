from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from media_service.domain.enums import TitleAnimation, TrailerLayoutStyle, TransitionType


@dataclass(frozen=True, slots=True)
class MediaClip:
    id: str
    key: str
    theme: str
    genres: tuple[str, ...]
    duration_seconds: float
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class MediaAudioTrack:
    id: str
    key: str
    mood: str
    title: str
    genres: tuple[str, ...]
    duration_seconds: float


@dataclass(frozen=True, slots=True)
class MediaCatalogSnapshot:
    version: int
    clips: tuple[MediaClip, ...]
    audio_tracks: tuple[MediaAudioTrack, ...]


@dataclass(frozen=True, slots=True)
class ColorCorrection:
    brightness: float = 0.0
    contrast: float = 1.0
    saturation: float = 1.0


@dataclass(frozen=True, slots=True)
class TrailerClipSpec:
    clip_id: str
    clip_key: str
    start_offset_seconds: float
    duration_seconds: float
    playback_speed: float
    zoom: float
    color_correction: ColorCorrection


@dataclass(frozen=True, slots=True)
class MovieMetadata:
    cache_key: str
    locale: str
    seed: str
    index: int
    title: str
    year: int
    genres: tuple[str, ...]
    tagline: str
    featured_actor: str
    director_credit: str = ""
    age_rating: str = ""
    badge: str = ""


@dataclass(frozen=True, slots=True)
class RenderPosterCommand:
    movie: MovieMetadata
    primary_clip: TrailerClipSpec


@dataclass(frozen=True, slots=True)
class RenderTrailerCommand:
    movie: MovieMetadata
    duration_seconds: float
    title_animation: TitleAnimation
    transition_type: TransitionType
    audio_track_id: str | None
    audio_track_key: str | None
    clips: tuple[TrailerClipSpec, ...]
    layout_style: TrailerLayoutStyle = TrailerLayoutStyle.HYBRID


@dataclass(frozen=True, slots=True)
class RenderedMedia:
    data: bytes
    content_type: str


@dataclass(frozen=True, slots=True)
class RenderedFile:
    path: Path
    content_type: str


@dataclass(frozen=True, slots=True)
class HealthStatus:
    status: str
    clip_count: int = 0
    audio_track_count: int = 0
