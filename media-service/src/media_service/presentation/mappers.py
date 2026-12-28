from __future__ import annotations

from media_service.domain import (
    ColorCorrection,
    HealthStatus,
    MediaCatalogSnapshot,
    MovieMetadata,
    RenderPosterCommand,
    RenderTrailerCommand,
    TitleAnimation,
    TrailerClipSpec,
    TrailerLayoutStyle,
    TransitionType,
)
from media_service.presentation.generated import media_service_pb2 as pb

_TITLE_ANIMATION_MAP: dict[int, TitleAnimation] = {
    pb.TITLE_ANIMATION_FADE_ZOOM: TitleAnimation.FADE_ZOOM,
    pb.TITLE_ANIMATION_SLIDE_UP: TitleAnimation.SLIDE_UP,
    pb.TITLE_ANIMATION_GLITCH: TitleAnimation.GLITCH,
    pb.TITLE_ANIMATION_KINETIC_SPLIT: TitleAnimation.KINETIC_SPLIT,
    pb.TITLE_ANIMATION_TYPEWRITER: TitleAnimation.TYPEWRITER,
}

_TRANSITION_TYPE_MAP: dict[int, TransitionType] = {
    pb.TRANSITION_TYPE_FADE: TransitionType.FADE,
    pb.TRANSITION_TYPE_DISSOLVE: TransitionType.DISSOLVE,
    pb.TRANSITION_TYPE_WIPE_LEFT: TransitionType.WIPE_LEFT,
    pb.TRANSITION_TYPE_WIPE_RIGHT: TransitionType.WIPE_RIGHT,
    pb.TRANSITION_TYPE_CIRCLE_OPEN: TransitionType.CIRCLE_OPEN,
}

_LAYOUT_STYLE_MAP: dict[int, TrailerLayoutStyle] = {
    pb.TRAILER_LAYOUT_STYLE_CARDS_ONLY: TrailerLayoutStyle.CARDS_ONLY,
    pb.TRAILER_LAYOUT_STYLE_VIDEO_OVERLAYS: TrailerLayoutStyle.VIDEO_OVERLAYS,
    pb.TRAILER_LAYOUT_STYLE_HYBRID: TrailerLayoutStyle.HYBRID,
}


def map_health_response(status: HealthStatus) -> pb.HealthResponse:
    return pb.HealthResponse(
        status=status.status,
        clip_count=status.clip_count,
        audio_track_count=status.audio_track_count,
    )


def map_catalog_response(snapshot: MediaCatalogSnapshot) -> pb.GetCatalogResponse:
    return pb.GetCatalogResponse(
        version=snapshot.version,
        clips=[
            pb.MediaClipInfo(
                id=clip.id,
                key=clip.key,
                theme=clip.theme,
                genres=list(clip.genres),
                duration_seconds=clip.duration_seconds,
                width=clip.width,
                height=clip.height,
            )
            for clip in snapshot.clips
        ],
        audio_tracks=[
            pb.MediaAudioTrackInfo(
                id=track.id,
                key=track.key,
                mood=track.mood,
                title=track.title,
                genres=list(track.genres),
                duration_seconds=track.duration_seconds,
            )
            for track in snapshot.audio_tracks
        ],
    )


def map_movie_metadata(proto: pb.MovieMetadata) -> MovieMetadata:
    return MovieMetadata(
        cache_key=proto.cache_key,
        locale=proto.locale,
        seed=proto.seed,
        index=proto.index,
        title=proto.title,
        year=proto.year,
        genres=tuple(proto.genres),
        tagline=proto.tagline,
        featured_actor=proto.featured_actor,
        director_credit=proto.director_credit,
        age_rating=proto.age_rating,
        badge=proto.badge,
    )


def map_clip_spec(proto: pb.TrailerClipSpec) -> TrailerClipSpec:
    cc = proto.color_correction
    color_correction = ColorCorrection(
        brightness=cc.brightness if proto.HasField("color_correction") else 0.0,
        contrast=cc.contrast if proto.HasField("color_correction") else 1.0,
        saturation=cc.saturation if proto.HasField("color_correction") else 1.0,
    )
    return TrailerClipSpec(
        clip_id=proto.clip_id,
        clip_key=proto.clip_key,
        start_offset_seconds=proto.start_offset_seconds,
        duration_seconds=proto.duration_seconds,
        playback_speed=proto.playback_speed or 1.0,
        zoom=proto.zoom or 1.0,
        color_correction=color_correction,
    )


def map_poster_command(request: pb.RenderPosterRequest) -> RenderPosterCommand:
    return RenderPosterCommand(
        movie=map_movie_metadata(request.movie),
        primary_clip=map_clip_spec(request.primary_clip),
    )


def map_trailer_command(request: pb.RenderTrailerRequest) -> RenderTrailerCommand:
    return RenderTrailerCommand(
        movie=map_movie_metadata(request.movie),
        duration_seconds=request.duration_seconds or 8.0,
        title_animation=_TITLE_ANIMATION_MAP.get(request.title_animation, TitleAnimation.FADE_ZOOM),
        transition_type=_TRANSITION_TYPE_MAP.get(request.transition_type, TransitionType.FADE),
        audio_track_id=request.audio_track_id or None,
        audio_track_key=request.audio_track_key or None,
        clips=tuple(map_clip_spec(clip) for clip in request.clips),
        layout_style=_LAYOUT_STYLE_MAP.get(request.layout_style, TrailerLayoutStyle.HYBRID),
    )
