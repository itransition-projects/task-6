import pytest

from media_service.domain import (
    ColorCorrection,
    TitleAnimation,
    TrailerClipSpec,
    TrailerLayoutStyle,
    TransitionType,
)
from media_service.infrastructure.rendering.ffmpeg_trailer import (
    TRANSITION_SECONDS,
    _compute_segment_durations,
    build_card_animation_filter,
    build_video_segment_filter,
    compute_xfade_offsets,
    map_xfade_transition,
)
from media_service.infrastructure.rendering.poster_renderer import format_subtitle


def test_compute_xfade_offsets_for_three_segments() -> None:
    offsets = compute_xfade_offsets([2.0, 1.0, 2.0], transition_seconds=0.35)

    assert offsets == pytest.approx([1.65, 2.30])


def test_map_xfade_transition_maps_fade_to_fadeblack() -> None:
    assert map_xfade_transition(TransitionType.FADE) == "fadeblack"
    assert map_xfade_transition(TransitionType.WIPE_LEFT) == "wipeleft"


def test_build_video_segment_filter_includes_letterbox_and_eq() -> None:
    clip = TrailerClipSpec(
        clip_id="c1",
        clip_key="clips/a.mp4",
        start_offset_seconds=0.5,
        duration_seconds=2.0,
        playback_speed=1.1,
        zoom=1.08,
        color_correction=ColorCorrection(brightness=0.05, contrast=1.15, saturation=1.1),
    )

    vf = build_video_segment_filter(clip, duration=2.0, width=854, height=480)

    assert "eq=brightness=0.050:contrast=1.150:saturation=1.100" in vf
    assert "drawbox=x=0:y=0:w=854" in vf
    assert "format=yuv420p" in vf


@pytest.mark.parametrize("animation", list(TitleAnimation))
def test_build_card_animation_filter_supports_all_animations(animation: TitleAnimation) -> None:
    vf = build_card_animation_filter(animation, duration=1.2, width=854, height=480)

    assert "fade=t=in" in vf
    assert "fade=t=out" in vf
    assert "format=yuv420p" in vf


def test_format_subtitle_limits_to_two_genres() -> None:
    assert format_subtitle(2026, ("action", "thriller", "drama")) == "2026 • ACTION • THRILLER"
    assert format_subtitle(2026, ("action", "thriller", "drama"), "PG-13") == "2026 • ACTION • THRILLER • PG-13"


@pytest.mark.parametrize("layout_style", list(TrailerLayoutStyle))
def test_compute_segment_durations_targets_13_seconds(layout_style: TrailerLayoutStyle) -> None:
    clips, cards = _compute_segment_durations(3, total_duration=13.0, layout_style=layout_style)
    n_transitions = len(clips) + len(cards) - 1
    net_duration = sum(clips) + sum(cards) - n_transitions * TRANSITION_SECONDS

    assert len(clips) == 3
    assert len(cards) == 1
    assert net_duration == pytest.approx(13.0, abs=0.05)
