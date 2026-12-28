from __future__ import annotations

import subprocess
import tempfile
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from media_service.application.ports import LocalAssetPort
from media_service.domain.enums import TitleAnimation, TransitionType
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
        f"tpad=stop_mode=clone:stop_duration=4,"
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
) -> tuple[list[float], list[float]]:
    """Return (clip_durations, card_durations) accounting for xfade overlaps."""
    if clip_count >= 3:
        raw_clips = [2.60, 2.50, 2.40]
        raw_cards = [1.25, 1.15, 1.85]
    elif clip_count == 2:
        raw_clips = [2.95, 2.75]
        raw_cards = [1.30, 2.05]
    else:
        raw_clips = [5.85]
        raw_cards = [2.50]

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
        total_duration = clamp(command.duration_seconds, 8.0, 12.0)
        clip_durations, card_durations = _compute_segment_durations(
            len(selected_clips), total_duration
        )

        with tempfile.TemporaryDirectory(prefix="task6_trailer_") as tmp_dir_str:
            tmp_dir = Path(tmp_dir_str)
            card_paths = self._generate_cards(command, len(card_durations), tmp_dir)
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
        tmp_dir: Path,
    ) -> list[Path]:
        movie = command.movie
        subtitle = format_subtitle(movie.year, movie.genres)
        specs: list[tuple[str, str | None, int]] = []

        if card_count == 3:
            specs.append((movie.tagline or "COMING SOON", None, 10))
            specs.append((movie.featured_actor or movie.title, None, 8))
            specs.append((movie.title, subtitle, 6))
        elif card_count == 2:
            specs.append((movie.tagline or "COMING SOON", None, 10))
            specs.append((movie.title, subtitle, 6))
        else:
            specs.append((movie.title, subtitle, 6))

        style_seed = f"{movie.seed}:{movie.index}"
        paths: list[Path] = []
        for idx, (title, sub, tracking) in enumerate(specs):
            img = render_title_card(
                title,
                subtitle=sub,
                genres=movie.genres,
                width=self._width,
                height=self._height,
                tracking=tracking,
                fonts=self._fonts,
                style_seed=style_seed,
            )
            path = tmp_dir / f"card_{idx}.png"
            img.convert("RGB").save(path, format="PNG")
            paths.append(path)
        return paths

    def _build_ffmpeg_command(
        self,
        *,
        command: RenderTrailerCommand,
        selected_clips: tuple[TrailerClipSpec, ...],
        clip_paths: list[Path],
        card_paths: list[Path],
        clip_durations: list[float],
        card_durations: list[float],
        audio_path: Path | None,
        total_duration: float,
        tmp_output: Path,
    ) -> list[str]:
        inputs: list[str] = []
        segments: list[TimelineSegment] = []
        next_idx = 0

        for idx, clip in enumerate(selected_clips):
            inputs.extend(["-i", str(clip_paths[idx])])
            segments.append(
                TimelineSegment(
                    kind="video",
                    duration=clip_durations[idx],
                    input_index=next_idx,
                    clip=clip,
                )
            )
            next_idx += 1

            if idx < len(card_paths):
                uses_zoompan = command.title_animation in {
                    TitleAnimation.FADE_ZOOM,
                    TitleAnimation.KINETIC_SPLIT,
                }
                if uses_zoompan:
                    inputs.extend(["-i", str(card_paths[idx])])
                else:
                    inputs.extend(
                        [
                            "-loop",
                            "1",
                            "-t",
                            f"{card_durations[idx] + 0.5:.3f}",
                            "-i",
                            str(card_paths[idx]),
                        ]
                    )
                segments.append(
                    TimelineSegment(
                        kind="card",
                        duration=card_durations[idx],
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
