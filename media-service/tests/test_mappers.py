from media_service.domain import (
    HealthStatus,
    MediaAudioTrack,
    MediaCatalogSnapshot,
    MediaClip,
    TitleAnimation,
    TrailerLayoutStyle,
    TransitionType,
)
from media_service.presentation.generated import media_service_pb2 as pb
from media_service.presentation.mappers import (
    map_catalog_response,
    map_health_response,
    map_poster_command,
    map_trailer_command,
)


def test_map_health_response() -> None:
    response = map_health_response(HealthStatus(status="ok", clip_count=10, audio_track_count=3))

    assert response.status == "ok"
    assert response.clip_count == 10
    assert response.audio_track_count == 3


def test_map_catalog_response() -> None:
    snapshot = MediaCatalogSnapshot(
        version=1,
        clips=(
            MediaClip(
                id="c1",
                key="clips/action/c1.mp4",
                theme="action",
                genres=("action", "thriller"),
                duration_seconds=4.0,
                width=854,
                height=480,
            ),
        ),
        audio_tracks=(
            MediaAudioTrack(
                id="t1",
                key="audio/action/t1.mp3",
                mood="action",
                title="Drive",
                genres=("action",),
                duration_seconds=12.0,
            ),
        ),
    )

    response = map_catalog_response(snapshot)

    assert response.version == 1
    assert len(response.clips) == 1
    assert response.clips[0].id == "c1"
    assert list(response.clips[0].genres) == ["action", "thriller"]
    assert len(response.audio_tracks) == 1
    assert response.audio_tracks[0].title == "Drive"


def test_map_poster_command_defaults_color_correction_when_unset() -> None:
    request = pb.RenderPosterRequest(
        movie=pb.MovieMetadata(
            cache_key="ru-RU:1:1",
            locale="ru-RU",
            seed="1",
            index=1,
            title="Горизонт",
            year=2026,
            genres=["sci-fi"],
            tagline="В ЭТОМ МАРТЕ",
            featured_actor="Иван Иванов",
        ),
        primary_clip=pb.TrailerClipSpec(clip_id="c1", clip_key="clips/c1.mp4"),
    )

    command = map_poster_command(request)

    assert command.movie.title == "Горизонт"
    assert command.primary_clip.playback_speed == 1.0
    assert command.primary_clip.zoom == 1.0
    assert command.primary_clip.color_correction.contrast == 1.0


def test_map_trailer_command_maps_enums_and_color_correction() -> None:
    request = pb.RenderTrailerRequest(
        movie=pb.MovieMetadata(
            cache_key="en-US:42:2",
            title="Night",
            year=2026,
            director_credit="A FILM BY JANE DOE",
            age_rating="PG-13",
            badge="Top 10",
        ),
        duration_seconds=13.0,
        title_animation=pb.TITLE_ANIMATION_GLITCH,
        transition_type=pb.TRANSITION_TYPE_WIPE_LEFT,
        layout_style=pb.TRAILER_LAYOUT_STYLE_VIDEO_OVERLAYS,
        audio_track_id="t1",
        audio_track_key="audio/t1.mp3",
        clips=[
            pb.TrailerClipSpec(
                clip_id="c1",
                clip_key="clips/c1.mp4",
                playback_speed=1.15,
                zoom=1.08,
                color_correction=pb.ColorCorrection(
                    brightness=0.05,
                    contrast=1.2,
                    saturation=1.1,
                ),
            )
        ],
    )

    command = map_trailer_command(request)

    assert command.movie.director_credit == "A FILM BY JANE DOE"
    assert command.movie.age_rating == "PG-13"
    assert command.movie.badge == "Top 10"
    assert command.title_animation == TitleAnimation.GLITCH
    assert command.transition_type == TransitionType.WIPE_LEFT
    assert command.layout_style == TrailerLayoutStyle.VIDEO_OVERLAYS
    assert command.clips[0].color_correction.contrast == 1.2
