from media_service.domain.models import TrailerClipSpec


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def build_video_grade_filter(clip: TrailerClipSpec, width: int, height: int) -> str:
    """Build shared scale + center crop + color grading (eq) ffmpeg filter segment."""
    zoom = clamp(clip.zoom, 1.0, 1.35)
    scaled_w = max(width, round(width * zoom / 2) * 2)
    scaled_h = max(height, round(height * zoom / 2) * 2)
    brightness = clamp(clip.color_correction.brightness, -0.35, 0.35)
    contrast = clamp(clip.color_correction.contrast, 0.6, 1.6)
    saturation = clamp(clip.color_correction.saturation, 0.2, 1.8)
    return (
        f"scale={scaled_w}:{scaled_h}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},"
        f"eq=brightness={brightness:.3f}:contrast={contrast:.3f}:saturation={saturation:.3f}"
    )
