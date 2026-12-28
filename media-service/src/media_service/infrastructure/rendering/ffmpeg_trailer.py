from __future__ import annotations

import subprocess
import tempfile
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from media_service.application.ports import LocalAssetPort
from media_service.domain.enums import TitleAnimation, TrailerLayoutStyle, TransitionType
from media_service.domain.errors import RenderError
from media_service.domain.models import (
    RenderedFile,
    RenderTrailerCommand,
    TrailerClipSpec,
)
from media_service.infrastructure.rendering.ffmpeg_filters import build_video_grade_filter, clamp
from media_service.infrastructure.rendering.poster_renderer import format_subtitle
from media_service.infrastructure.rendering.typography import (
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    LETTERBOX_RATIO,
    FontRegistry,
    render_title_card,
    render_video_text_overlay,
)

FPS = 24
TRANSITION_SECONDS = 0.35

_XFADE_MAP: dict[TransitionType, str] = {
    TransitionType.FADE: "fadeblack",
    TransitionType.DISSOLVE: "dissolve",
    TransitionType.WIPE_LEFT: "wipeleft",
    TransitionType.WIPE_RIGHT: "wiperight",
    TransitionType.CIRCLE_OPEN: "circleopen",
}


@dataclass(frozen=True, slots=True)
class TimelineSegment:
    kind: str
    duration: float
    input_index: int
    clip: TrailerClipSpec | None = None
    overlay_input_index: int | None = None


def _anim_fade_zoom(frames: int, width: int, height: int) -> str:
    return (
        f"zoompan=z='min(1.0+0.0022*on,1.07)':d={frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={width}x{height}:fps={FPS}"
    )


def _anim_slide_up(frames: int, width: int, height: int) -> str:
    return (
        f"scale={width}:{height},"
        f"pad={width}:{height + 40}:0:40:color=black,"
        f"crop={width}:{height}:0:'max(0,40*(1-min(1,t/0.45)))'"
    )


def _anim_glitch(frames: int, width: int, height: int) -> str:
    return (
        "rgbashift=rh=8:bh=-8:edge=smear:"
        "enable='between(t,0,0.12)+between(t,0.18,0.28)'"
    )


def _anim_kinetic_split(frames: int, width: int, height: int) -> str:
    return (
        f"zoompan=z='max(1.0,1.12-0.01*on)':d={frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={width}x{height}:fps={FPS}"
    )


def _anim_typewriter(frames: int, width: int, height: int) -> str:
    return (
        f"pad={width + 80}:{height}:0:0:color=black,"
        f"crop={width}:{height}:'min(80,80*max(0,1-t/0.45))':0"
    )


_ANIMATION_BUILDERS: dict[TitleAnimation, Callable[[int, int, int], str]] = {
    TitleAnimation.FADE_ZOOM: _anim_fade_zoom,
    TitleAnimation.SLIDE_UP: _anim_slide_up,
    TitleAnimation.GLITCH: _anim_glitch,
    TitleAnimation.KINETIC_SPLIT: _anim_kinetic_split,
    TitleAnimation.TYPEWRITER: _anim_typewriter,
}


def map_xfade_transition(transition: TransitionType) -> str:
    return _XFADE_MAP.get(transition, "fadeblack")


def compute_xfade_offsets(durations: list[float], transition_seconds: float) -> list[float]:
    """Compute exact xfade offset timestamps for sequential segments."""
    if len(durations) < 2:
        return []
    offsets: list[float] = []
    elapsed = durations[0]
    for idx in range(1, len(durations)):
        offset = max(0.05, elapsed - transition_seconds)
        offsets.append(offset)
        elapsed = offset + durations[idx]
    return offsets


def build_video_segment_filter(
    clip: TrailerClipSpec,
    duration: float,
    width: int,
    height: int,
) -> str:
    speed = clamp(clip.playback_speed, 0.65, 1.5)
    grade = build_video_grade_filter(clip, width, height)

    active_h = round(width / LETTERBOX_RATIO)
    bar_h = max(0, (height - active_h) // 2)
    letterbox = ""
    if bar_h > 0:
        letterbox = (
            f",drawbox=x=0:y=0:w={width}:h={bar_h}:color=black:t=fill"
            f",drawbox=x=0:y={height - bar_h}:w={width}:h={bar_h}:color=black:t=fill"
        )

    start_offset = clamp(clip.start_offset_seconds, 0.0, 0.65)
    return (
        f"trim=start={start_offset:.3f},"
        f"setpts=(PTS-STARTPTS)/{speed:.3f},"
        f"tpad=stop_mode=clone:stop_duration=6,"
        f"trim=duration={duration:.3f},setpts=PTS-STARTPTS,"
        f"{grade}{letterbox},"
        f"fps={FPS},setsar=1,format=yuv420p"
    )


def build_card_animation_filter(
    animation: TitleAnimation,
    duration: float,
    width: int,
    height: int,
) -> str:
    frames = max(2, round(duration * FPS))
    base = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    builder = _ANIMATION_BUILDERS.get(animation, _anim_fade_zoom)
    anim = builder(frames, width, height)

    fade_out_start = max(0.05, duration - 0.25)
    return (
        f"{base},{anim},"
        f"fade=t=in:st=0:d=0.2,fade=t=out:st={fade_out_start:.3f}:d=0.25,"
        f"fps={FPS},setsar=1,trim=duration={duration:.3f},setpts=PTS-STARTPTS,format=yuv420p"
    )


def _compute_segment_durations(
    clip_count: int,
    total_duration: float,
    layout_style: TrailerLayoutStyle = TrailerLayoutStyle.VIDEO_OVERLAYS,
) -> tuple[list[float], list[float]]:
    """Return (clip_durations, card_durations) accounting for xfade overlaps.

    Always keeps only a single final solid End Title Card so the vast majority
    of the trailer is continuous video footage with transparent RGBA overlays.
    """
    _ = layout_style
    if clip_count >= 3:
        raw_clips = [3.85, 3.70, 3.65]
        raw_cards = [2.85]
    elif clip_count == 2:
        raw_clips = [5.40, 5.45]
        raw_cards = [2.85]
    else:
        raw_clips = [10.50]
        raw_cards = [2.85]

    n_transitions = len(raw_clips) + len(raw_cards) - 1
    raw_total = sum(raw_clips) + sum(raw_cards) - n_transitions * TRANSITION_SECONDS
    target_gross = total_duration + n_transitions * TRANSITION_SECONDS
    raw_gross = raw_total + n_transitions * TRANSITION_SECONDS
    scale = target_gross / max(raw_gross, 0.5)

    return (
        [max(0.8, d * scale) for d in raw_clips],
        [max(0.8, d * scale) for d in raw_cards],
    )


class FfmpegTrailerRenderer:
    """Implements TrailerRendererPort using Pillow title cards + ffmpeg xfade assembly."""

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

    def render_trailer(self, command: RenderTrailerCommand, output_path: Path) -> RenderedFile:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        selected_clips = command.clips[:3]
        total_duration = clamp(command.duration_seconds, 8.0, 15.0)
        layout_style = command.layout_style
        clip_durations, card_durations = _compute_segment_durations(
            len(selected_clips), total_duration, layout_style
        )

        with tempfile.TemporaryDirectory(prefix="task6_trailer_") as tmp_dir_str:
            tmp_dir = Path(tmp_dir_str)
            card_paths = self._generate_cards(command, len(card_durations), layout_style, tmp_dir)
            overlay_paths = self._generate_video_overlays(
                command, len(selected_clips), layout_style, tmp_dir
            )
            clip_paths = [self._asset_store.get_local_path(c.clip_key) for c in selected_clips]
            audio_path = (
                self._asset_store.get_local_path(command.audio_track_key)
                if command.audio_track_key
                else None
            )

            tmp_output = output_path.with_name(f"{output_path.name}.{uuid.uuid4().hex}.tmp")
            args = self._build_ffmpeg_command(
                command=command,
                selected_clips=selected_clips,
                clip_paths=clip_paths,
                card_paths=card_paths,
                overlay_paths=overlay_paths,
                clip_durations=clip_durations,
                card_durations=card_durations,
                audio_path=audio_path,
                total_duration=total_duration,
                tmp_output=tmp_output,
            )

            try:
                result = subprocess.run(args, capture_output=True, check=False, timeout=110)
                if result.returncode != 0 or not tmp_output.exists():
                    stderr = result.stderr.decode("utf-8", errors="replace").strip()
                    raise RenderError(f"ffmpeg trailer render failed: {stderr or 'unknown error'}")
                tmp_output.replace(output_path)
            except subprocess.TimeoutExpired as exc:
                tmp_output.unlink(missing_ok=True)
                raise RenderError("ffmpeg trailer render timed out") from exc
            except Exception:
                tmp_output.unlink(missing_ok=True)
                raise

        return RenderedFile(path=output_path, content_type="video/mp4")

    def _generate_cards(
        self,
        command: RenderTrailerCommand,
        card_count: int,
        layout_style: TrailerLayoutStyle,
        tmp_dir: Path,
    ) -> list[Path]:
        _ = (card_count, layout_style)
        movie = command.movie
        subtitle = format_subtitle(movie.year, movie.genres, movie.age_rating)
        style_seed = f"{movie.seed}:{movie.index}"
        img = render_title_card(
            movie.title,
            subtitle=subtitle,
            genres=movie.genres,
            width=self._width,
            height=self._height,
            tracking=6,
            fonts=self._fonts,
            style_seed=style_seed,
        )
        path = tmp_dir / "card_0.png"
        img.convert("RGB").save(path, format="PNG")
        return [path]

    def _generate_video_overlays(
        self,
        command: RenderTrailerCommand,
        clip_count: int,
        layout_style: TrailerLayoutStyle,
        tmp_dir: Path,
    ) -> dict[int, Path]:
        movie = command.movie
        style_seed = f"{movie.seed}:{movie.index}"
        director_or_tagline = movie.director_credit.strip() or movie.tagline or "COMING SOON"
        badge = movie.badge.strip() or None

        if layout_style == TrailerLayoutStyle.CARDS_ONLY:
            positions = ("lower", "center", "lower")
        elif layout_style == TrailerLayoutStyle.HYBRID:
            positions = ("center", "lower", "lower")
        else:
            positions = ("center", "center", "center")

        overlay_specs: dict[int, tuple[str, str | None, str]] = {
            0: (director_or_tagline, badge, positions[0]),
        }
        if clip_count >= 2:
            overlay_specs[1] = (movie.tagline or "COMING SOON", None, positions[1])
        if clip_count >= 3:
            clip2_text = movie.featured_actor.strip() or badge or movie.tagline or movie.title
            overlay_specs[2] = (clip2_text, None, positions[2])

        paths: dict[int, Path] = {}
        for clip_idx, (text, subtitle, position) in overlay_specs.items():
            img = render_video_text_overlay(
                text,
                subtitle=subtitle,
                genres=movie.genres,
                width=self._width,
                height=self._height,
                position=position,
                fonts=self._fonts,
                style_seed=style_seed,
            )
            path = tmp_dir / f"overlay_{clip_idx}.png"
            img.save(path, format="PNG")
            paths[clip_idx] = path
        return paths

    def _build_ffmpeg_command(
        self,
        *,
        command: RenderTrailerCommand,
        selected_clips: tuple[TrailerClipSpec, ...],
        clip_paths: list[Path],
        card_paths: list[Path],
        overlay_paths: dict[int, Path],
        clip_durations: list[float],
        card_durations: list[float],
        audio_path: Path | None,
        total_duration: float,
        tmp_output: Path,
    ) -> list[str]:
        inputs: list[str] = []
        segments: list[TimelineSegment] = []
        next_idx = 0

        cards_after_clip: dict[int, int] = {}
        if len(card_paths) == len(selected_clips):
            for idx in range(len(card_paths)):
                cards_after_clip[idx] = idx
        elif len(card_paths) == 2 and len(selected_clips) >= 3:
            cards_after_clip[0] = 0
            cards_after_clip[len(selected_clips) - 1] = 1
        elif len(card_paths) == 1:
            cards_after_clip[len(selected_clips) - 1] = 0
        else:
            for card_idx in range(len(card_paths)):
                cards_after_clip[min(card_idx, len(selected_clips) - 1)] = card_idx

        uses_zoompan = command.title_animation in {
            TitleAnimation.FADE_ZOOM,
            TitleAnimation.KINETIC_SPLIT,
        }

        for idx, clip in enumerate(selected_clips):
            clip_input_idx = next_idx
            inputs.extend(["-i", str(clip_paths[idx])])
            next_idx += 1

            overlay_input_idx: int | None = None
            if idx in overlay_paths:
                ov_duration = max(0.9, min(clip_durations[idx] - 0.6, 2.45))
                overlay_input_idx = next_idx
                inputs.extend(
                    [
                        "-loop",
                        "1",
                        "-framerate",
                        str(FPS),
                        "-t",
                        f"{ov_duration:.3f}",
                        "-i",
                        str(overlay_paths[idx]),
                    ]
                )
                next_idx += 1

            segments.append(
                TimelineSegment(
                    kind="video",
                    duration=clip_durations[idx],
                    input_index=clip_input_idx,
                    clip=clip,
                    overlay_input_index=overlay_input_idx,
                )
            )

            if idx in cards_after_clip:
                card_idx = cards_after_clip[idx]
                if uses_zoompan:
                    inputs.extend(["-i", str(card_paths[card_idx])])
                else:
                    inputs.extend(
                        [
                            "-loop",
                            "1",
                            "-t",
                            f"{card_durations[card_idx] + 0.5:.3f}",
                            "-i",
                            str(card_paths[card_idx]),
                        ]
                    )
                segments.append(
                    TimelineSegment(
                        kind="card",
                        duration=card_durations[card_idx],
                        input_index=next_idx,
                    )
                )
                next_idx += 1

        audio_input_idx = next_idx
        if audio_path is not None:
            inputs.extend(["-stream_loop", "-1", "-i", str(audio_path)])
        else:
            inputs.extend(
                [
                    "-f",
                    "lavfi",
                    "-t",
                    f"{total_duration:.3f}",
                    "-i",
                    "anullsrc=channel_layout=stereo:sample_rate=48000",
                ]
            )

        filter_parts: list[str] = []
        for idx, seg in enumerate(segments):
            if seg.kind == "video" and seg.clip is not None:
                vf = build_video_segment_filter(seg.clip, seg.duration, self._width, self._height)
                if seg.overlay_input_index is not None:
                    ov_start = 0.40
                    ov_dur = max(0.9, min(seg.duration - 0.6, 2.45))
                    fade_out_st = max(0.1, ov_dur - 0.35)
                    filter_parts.append(f"[{seg.input_index}:v]{vf}[vb{idx}]")
                    filter_parts.append(
                        f"[{seg.overlay_input_index}:v]format=rgba,"
                        f"scale={self._width}:{self._height},"
                        f"fade=t=in:st=0:d=0.35:alpha=1,"
                        f"fade=t=out:st={fade_out_st:.3f}:d=0.35:alpha=1,"
                        f"setpts=PTS+{ov_start:.3f}/TB[ov{idx}]"
                    )
                    filter_parts.append(
                        f"[vb{idx}][ov{idx}]overlay=0:0:eof_action=pass:shortest=0,"
                        f"format=yuv420p[v{idx}]"
                    )
                else:
                    filter_parts.append(f"[{seg.input_index}:v]{vf}[v{idx}]")
            else:
                vf = build_card_animation_filter(
                    command.title_animation,
                    seg.duration,
                    self._width,
                    self._height,
                )
                filter_parts.append(f"[{seg.input_index}:v]{vf}[v{idx}]")

        transition = map_xfade_transition(command.transition_type)
        offsets = compute_xfade_offsets([s.duration for s in segments], TRANSITION_SECONDS)

        prev_label = "v0"
        for idx, offset in enumerate(offsets, start=1):
            out_label = f"xf{idx}"
            filter_parts.append(
                f"[{prev_label}][v{idx}]xfade=transition={transition}:"
                f"duration={TRANSITION_SECONDS:.3f}:offset={offset:.3f}[{out_label}]"
            )
            prev_label = out_label

        filter_parts.append(f"[{prev_label}]format=yuv420p[vout]")

        fade_out_start = max(0.0, total_duration - 0.9)
        filter_parts.append(
            f"[{audio_input_idx}:a]atrim=duration={total_duration:.3f},"
            f"asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=0.4,"
            f"afade=t=out:st={fade_out_start:.3f}:d=0.9,"
            f"aformat=sample_rates=48000:channel_layouts=stereo[aout]"
        )

        filter_complex = ";".join(filter_parts)

        return [
            self._ffmpeg_bin,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-t",
            f"{total_duration:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            "-threads",
            "2",
            "-f",
            "mp4",
            str(tmp_output),
        ]
