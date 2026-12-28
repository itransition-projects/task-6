from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DEFAULT_WIDTH = 854
DEFAULT_HEIGHT = 480
LETTERBOX_RATIO = 2.39

_DISPLAY_FONT_CANDIDATES = (
    "Montserrat-Black.ttf",
    "Montserrat-Bold.ttf",
    "Oswald-Bold.ttf",
    "BebasNeue-Bold.ttf",
    "BebasNeue-Regular.ttf",
)
_BODY_FONT_CANDIDATES = (
    "Montserrat-Medium.ttf",
    "Montserrat-Regular.ttf",
    "Inter-Medium.ttf",
    "Oswald-Regular.ttf",
)
_SYSTEM_DISPLAY_FALLBACKS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
)
_SYSTEM_BODY_FALLBACKS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
)


class CardStyle(StrEnum):
    CINEMA_GOLD = "cinema_gold"
    NEON_CYBER = "neon_cyber"
    CRIMSON_NOIR = "crimson_noir"
    SUNSET_FLARE = "sunset_flare"
    MINIMAL_LIGHT = "minimal_light"
    EMERALD_MYSTERY = "emerald_mystery"


@dataclass(frozen=True, slots=True)
class ThemePalette:
    style: CardStyle
    accent: tuple[int, int, int]
    secondary_accent: tuple[int, int, int]
    bg_center: tuple[int, int, int]
    bg_edge: tuple[int, int, int]
    text_color: tuple[int, int, int, int]
    subtitle_color: tuple[int, int, int, int]
    glow_color: tuple[int, int, int, int]
    is_light: bool = False


STYLE_PRESETS: tuple[ThemePalette, ...] = (
    ThemePalette(
        style=CardStyle.CINEMA_GOLD,
        accent=(226, 184, 96),
        secondary_accent=(168, 126, 56),
        bg_center=(48, 38, 22),
        bg_edge=(9, 8, 7),
        text_color=(250, 236, 200, 255),
        subtitle_color=(218, 198, 152, 235),
        glow_color=(226, 184, 96, 115),
    ),
    ThemePalette(
        style=CardStyle.NEON_CYBER,
        accent=(56, 220, 236),
        secondary_accent=(232, 68, 168),
        bg_center=(22, 28, 62),
        bg_edge=(8, 10, 22),
        text_color=(244, 252, 255, 255),
        subtitle_color=(168, 236, 248, 235),
        glow_color=(56, 220, 236, 130),
    ),
    ThemePalette(
        style=CardStyle.CRIMSON_NOIR,
        accent=(218, 46, 62),
        secondary_accent=(138, 24, 34),
        bg_center=(52, 14, 20),
        bg_edge=(8, 5, 7),
        text_color=(252, 246, 246, 255),
        subtitle_color=(232, 178, 182, 235),
        glow_color=(218, 46, 62, 125),
    ),
    ThemePalette(
        style=CardStyle.SUNSET_FLARE,
        accent=(246, 146, 62),
        secondary_accent=(164, 62, 128),
        bg_center=(68, 28, 42),
        bg_edge=(14, 9, 18),
        text_color=(255, 244, 228, 255),
        subtitle_color=(246, 200, 158, 235),
        glow_color=(246, 146, 62, 130),
    ),
    ThemePalette(
        style=CardStyle.MINIMAL_LIGHT,
        accent=(34, 34, 38),
        secondary_accent=(162, 66, 48),
        bg_center=(244, 238, 226),
        bg_edge=(216, 206, 190),
        text_color=(24, 24, 28, 255),
        subtitle_color=(82, 74, 66, 235),
        glow_color=(162, 66, 48, 35),
        is_light=True,
    ),
    ThemePalette(
        style=CardStyle.EMERALD_MYSTERY,
        accent=(68, 206, 154),
        secondary_accent=(42, 128, 118),
        bg_center=(14, 46, 40),
        bg_edge=(5, 12, 12),
        text_color=(236, 250, 244, 255),
        subtitle_color=(164, 222, 198, 235),
        glow_color=(68, 206, 154, 115),
    ),
)

_PRESETS_BY_STYLE: dict[CardStyle, ThemePalette] = {
    preset.style: preset for preset in STYLE_PRESETS
}


def _seed_from_text(text: str) -> int:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def resolve_palette(
    genres: tuple[str, ...] = (),
    style_seed: str | None = None,
    style_override: CardStyle | None = None,
) -> ThemePalette:
    """Resolve a cohesive cinematic theme deterministically regardless of locale."""
    if style_override is not None:
        return _PRESETS_BY_STYLE[style_override]

    key = style_seed if style_seed else "|".join(g.strip().lower() for g in genres)
    if not key:
        return STYLE_PRESETS[0]
    index = _seed_from_text(key) % len(STYLE_PRESETS)
    return STYLE_PRESETS[index]


@lru_cache(maxsize=64)
def _load_truetype(path_str: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path_str, size=size)


class FontRegistry:
    """Loads cinematic OFL fonts from assets/fonts with clean cross-platform fallbacks."""

    def __init__(self, fonts_dir: Path | None = None) -> None:
        self._fonts_dir = fonts_dir or (Path(__file__).resolve().parents[4] / "assets" / "fonts")
        self._display_path = self._find_font(_DISPLAY_FONT_CANDIDATES, _SYSTEM_DISPLAY_FALLBACKS)
        self._body_path = self._find_font(_BODY_FONT_CANDIDATES, _SYSTEM_BODY_FALLBACKS)

    def _find_font(
        self,
        local_candidates: tuple[str, ...],
        system_fallbacks: tuple[str, ...],
    ) -> Path | None:
        if self._fonts_dir.is_dir():
            for name in local_candidates:
                candidate = self._fonts_dir / name
                if candidate.is_file():
                    return candidate
        for raw_path in system_fallbacks:
            candidate = Path(raw_path)
            if candidate.is_file():
                return candidate
        return None

    def display(self, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        if self._display_path is not None:
            return _load_truetype(str(self._display_path), size)
        return ImageFont.load_default()

    def body(self, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        if self._body_path is not None:
            return _load_truetype(str(self._body_path), size)
        return ImageFont.load_default()


def _letterbox_bar_height(width: int, height: int) -> int:
    active_height = round(width / LETTERBOX_RATIO)
    if active_height >= height:
        return 0
    return max(0, (height - active_height) // 2)


def _measure_tracked_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    tracking: int,
) -> int:
    if not text:
        return 0
    total = 0.0
    for idx, char in enumerate(text):
        total += draw.textlength(char, font=font)
        if idx < len(text) - 1:
            total += tracking
    return round(total)


def _draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    center_x: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: tuple[int, int, int, int],
    tracking: int,
) -> None:
    if not text:
        return
    width = _measure_tracked_width(draw, text, font, tracking)
    cursor_x = float(center_x - width / 2)
    for idx, char in enumerate(text):
        draw.text((cursor_x, y), char, font=font, fill=fill)
        cursor_x += draw.textlength(char, font=font)
        if idx < len(text) - 1:
            cursor_x += tracking


def _wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
    tracking: int,
    max_lines: int = 2,
) -> list[str]:
    words = text.split()
    if not words:
        return [""]

    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if _measure_tracked_width(draw, candidate, font, tracking) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines - 1:
                break
    remaining_idx = sum(len(line.split()) for line in lines)
    tail = " ".join(words[remaining_idx:])
    if tail:
        lines.append(tail)
    return lines[:max_lines]


def _fit_title_font(
    draw: ImageDraw.ImageDraw,
    fonts: FontRegistry,
    text: str,
    max_width: int,
    start_size: int,
    min_size: int,
    tracking: int,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, list[str], int]:
    for size in range(start_size, min_size - 1, -2):
        font = fonts.display(size)
        lines = _wrap_text(draw, text, font, max_width, tracking, max_lines=2)
        widest = max(_measure_tracked_width(draw, line, font, tracking) for line in lines)
        if widest <= max_width:
            return font, lines, size

    font = fonts.display(min_size)
    lines = _wrap_text(draw, text, font, max_width, tracking, max_lines=2)
    return font, lines, min_size


def _make_cinematic_background(
    width: int,
    height: int,
    palette: ThemePalette,
    grain_seed: int,
    grain_strength: float = 5.0,
) -> Image.Image:
    y = np.linspace(-1.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    center = np.array(palette.bg_center, dtype=np.float32)
    edge = np.array(palette.bg_edge, dtype=np.float32)
    accent = np.array(palette.accent, dtype=np.float32)
    secondary = np.array(palette.secondary_accent, dtype=np.float32)

    if palette.style == CardStyle.NEON_CYBER:
        diag = np.clip((x + y + 2.0) / 4.0, 0.0, 1.0)
        rgb = edge + (center - edge) * (1.0 - np.abs(y) * 0.7)[..., None]
        rgb = rgb + accent * (0.14 * (1.0 - diag))[..., None]
        rgb = rgb + secondary * (0.16 * diag)[..., None]
        scanlines = (np.arange(height) % 4 == 0).astype(np.float32)[:, None, None]
        rgb = rgb * (1.0 - 0.14 * scanlines)
    elif palette.style == CardStyle.SUNSET_FLARE:
        radius = np.sqrt((x * 0.85) ** 2 + (y * 1.45) ** 2)
        blend = np.clip(1.0 - radius, 0.0, 1.0) ** 1.4
        rgb = edge + (center - edge) * blend[..., None]
        streak = np.exp(-((y * 11.0) ** 2)) * np.exp(-((x * 1.2) ** 2))
        rgb = rgb + accent * (0.34 * streak)[..., None]
        rgb = rgb + secondary * (0.18 * np.clip(x * 0.5 + 0.5, 0.0, 1.0))[..., None]
    elif palette.style == CardStyle.CRIMSON_NOIR:
        radius = np.sqrt((x * 1.05) ** 2 + ((y + 0.25) * 1.25) ** 2)
        blend = np.clip(1.0 - radius, 0.0, 1.0) ** 1.7
        rgb = edge + (center - edge) * blend[..., None]
        rgb = rgb + accent * (0.12 * (1.0 - np.clip(np.abs(y), 0.0, 1.0)))[..., None]
    elif palette.style == CardStyle.MINIMAL_LIGHT:
        radius = np.sqrt((x * 0.82) ** 2 + (y * 1.1) ** 2)
        blend = np.clip(1.0 - radius * 0.72, 0.0, 1.0) ** 1.2
        rgb = edge + (center - edge) * blend[..., None]
        grain_strength = 3.2
    else:
        radius = np.sqrt((x * 0.92) ** 2 + (y * 1.32) ** 2)
        blend = np.clip(1.0 - radius, 0.0, 1.0) ** 1.45
        rgb = edge + (center - edge) * blend[..., None]
        rgb = rgb + accent * (0.08 * blend)[..., None]

    rng = np.random.default_rng(grain_seed)
    noise = rng.normal(0.0, grain_strength, size=(height, width, 1)).astype(np.float32)
    rgb = np.clip(rgb + noise, 0, 255).astype(np.uint8)

    return Image.fromarray(rgb, mode="RGB").convert("RGBA")


def _apply_letterbox(image: Image.Image) -> Image.Image:
    bar = _letterbox_bar_height(image.width, image.height)
    if bar <= 0:
        return image
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, image.width, bar), fill=(0, 0, 0, 255))
    draw.rectangle((0, image.height - bar, image.width, image.height), fill=(0, 0, 0, 255))
    return image


def _draw_glowing_lines(
    base: Image.Image,
    lines: list[str],
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    tracking: int,
    start_y: int,
    line_step: int,
    text_color: tuple[int, int, int, int],
    glow_color: tuple[int, int, int, int],
    glow_radius: float = 8.0,
    is_light: bool = False,
) -> Image.Image:
    cx = base.width // 2
    combined = base

    if not is_light:
        glow_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(glow_layer)
        for idx, line in enumerate(lines):
            _draw_tracked_text(
                glow_draw, cx, start_y + idx * line_step, line, font, glow_color, tracking
            )
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=glow_radius))
        combined = Image.alpha_composite(combined, glow_layer)

    text_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    if not is_light:
        shadow_draw = ImageDraw.Draw(text_layer)
        for idx, line in enumerate(lines):
            _draw_tracked_text(
                shadow_draw,
                cx,
                start_y + idx * line_step + 2,
                line,
                font,
                (0, 0, 0, 185),
                tracking,
            )
        text_layer = text_layer.filter(ImageFilter.GaussianBlur(radius=2.5))

    sharp_draw = ImageDraw.Draw(text_layer)
    for idx, line in enumerate(lines):
        _draw_tracked_text(
            sharp_draw, cx, start_y + idx * line_step, line, font, text_color, tracking
        )

    return Image.alpha_composite(combined, text_layer)


def _draw_accent_rule(
    image: Image.Image,
    y: int,
    half_width: int,
    color: tuple[int, int, int],
    alpha: int = 200,
    width: int = 2,
) -> None:
    cx = image.width // 2
    draw = ImageDraw.Draw(image)
    draw.line(
        ((cx - half_width, y), (cx + half_width, y)),
        fill=(color[0], color[1], color[2], alpha),
        width=width,
    )


def _draw_style_ornaments(
    image: Image.Image,
    palette: ThemePalette,
    top_y: int,
    bottom_y: int,
) -> None:
    draw = ImageDraw.Draw(image)
    w, h = image.size
    bar = _letterbox_bar_height(w, h)
    accent = (*palette.accent, 215)
    secondary = (*palette.secondary_accent, 185)

    if palette.style == CardStyle.CINEMA_GOLD:
        pad_x, pad_y = 48, bar + 26
        arm = 34
        for sx, dx in ((pad_x, arm), (w - pad_x, -arm)):
            for sy, dy in ((pad_y, arm), (h - pad_y, -arm)):
                draw.line(((sx, sy), (sx + dx, sy)), fill=accent, width=2)
                draw.line(((sx, sy), (sx, sy + dy)), fill=accent, width=2)
        _draw_accent_rule(image, top_y, 130, palette.accent, alpha=210)
        _draw_accent_rule(image, bottom_y, 130, palette.accent, alpha=210)
    elif palette.style == CardStyle.NEON_CYBER:
        lx, rx = 74, w - 74
        by_top, by_bot = max(bar + 34, top_y - 12), min(h - bar - 34, bottom_y + 12)
        draw.line(((lx, by_top), (lx, by_bot)), fill=accent, width=3)
        draw.line(((lx, by_top), (lx + 24, by_top)), fill=accent, width=3)
        draw.line(((lx, by_bot), (lx + 24, by_bot)), fill=accent, width=3)
        draw.line(((rx, by_top), (rx, by_bot)), fill=secondary, width=3)
        draw.line(((rx, by_top), (rx - 24, by_top)), fill=secondary, width=3)
        draw.line(((rx, by_bot), (rx - 24, by_bot)), fill=secondary, width=3)
    elif palette.style == CardStyle.CRIMSON_NOIR:
        draw.rectangle((0, bar, 10, h - bar), fill=accent)
        draw.rectangle((w - 10, bar, w, h - bar), fill=accent)
        _draw_accent_rule(image, top_y, 150, palette.accent, alpha=225, width=3)
        _draw_accent_rule(image, bottom_y, 90, palette.accent, alpha=170, width=2)
    elif palette.style == CardStyle.MINIMAL_LIGHT:
        draw.rectangle((42, bar + 22, w - 42, h - bar - 22), outline=(34, 34, 38, 120), width=2)
        _draw_accent_rule(image, top_y, 44, palette.secondary_accent, alpha=230, width=3)
        _draw_accent_rule(image, bottom_y, 44, palette.secondary_accent, alpha=230, width=3)
    elif palette.style == CardStyle.EMERALD_MYSTERY:
        bx1, bx2 = 104, w - 104
        by1, by2 = max(bar + 28, top_y - 18), min(h - bar - 28, bottom_y + 18)
        draw.rectangle((bx1, by1, bx2, by2), outline=(*palette.accent, 140), width=1)
        _draw_accent_rule(image, top_y, 110, palette.accent, alpha=200)
        _draw_accent_rule(image, bottom_y, 110, palette.accent, alpha=200)
    else:
        _draw_accent_rule(image, top_y, 120, palette.accent, alpha=220)
        _draw_accent_rule(image, bottom_y, 120, palette.secondary_accent, alpha=190)


def render_title_card(
    title: str,
    *,
    subtitle: str | None = None,
    genres: tuple[str, ...] = (),
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    tracking: int = 6,
    fonts: FontRegistry | None = None,
    grain_seed: int | None = None,
    style_seed: str | None = None,
    style_override: CardStyle | None = None,
) -> Image.Image:
    """Render a styled cinematic intertitle or end-card image (RGBA)."""
    registry = fonts or FontRegistry()
    palette = resolve_palette(genres, style_seed=style_seed, style_override=style_override)
    seed = grain_seed if grain_seed is not None else _seed_from_text(f"{title}|{subtitle}")
    canvas = _make_cinematic_background(width, height, palette, grain_seed=seed)

    probe = ImageDraw.Draw(canvas)
    max_width = int(width * 0.76)
    upper_title = title.strip().upper()
    font, lines, size = _fit_title_font(
        probe,
        registry,
        upper_title,
        max_width=max_width,
        start_size=int(height * 0.112),
        min_size=24,
        tracking=tracking,
    )

    line_step = int(size * 1.24)
    block_height = len(lines) * line_step - (line_step - size)
    has_subtitle = bool(subtitle and subtitle.strip())
    total_height = block_height + (46 if has_subtitle else 0)
    start_y = (height - total_height) // 2

    top_rule_y = start_y - 22
    bottom_y = start_y + block_height + 16
    bottom_rule_y = bottom_y + 32 if has_subtitle else bottom_y + 6

    _draw_style_ornaments(canvas, palette, top_rule_y, bottom_rule_y)
    canvas = _draw_glowing_lines(
        canvas,
        lines,
        font=font,
        tracking=tracking,
        start_y=start_y,
        line_step=line_step,
        text_color=palette.text_color,
        glow_color=palette.glow_color,
        glow_radius=9.0,
        is_light=palette.is_light,
    )

    if has_subtitle and subtitle is not None:
        sub_font = registry.body(max(13, int(height * 0.036)))
        sub_draw = ImageDraw.Draw(canvas)
        _draw_tracked_text(
            sub_draw,
            width // 2,
            bottom_y,
            subtitle.strip().upper(),
            sub_font,
            palette.subtitle_color,
            tracking=3,
        )

    return _apply_letterbox(canvas)


def render_poster_overlay(
    title: str,
    *,
    subtitle: str,
    genres: tuple[str, ...] = (),
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    fonts: FontRegistry | None = None,
    style_seed: str | None = None,
    style_override: CardStyle | None = None,
) -> Image.Image:
    """Render a transparent RGBA overlay with bottom scrim, letterbox bars, and title."""
    registry = fonts or FontRegistry()
    palette = resolve_palette(genres, style_seed=style_seed, style_override=style_override)
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))

    bar = _letterbox_bar_height(width, height)
    y_norm = np.linspace(0.0, 1.0, height, dtype=np.float32)
    scrim_alpha = np.clip((y_norm - 0.36) / 0.56, 0.0, 1.0) ** 1.4 * 225.0
    scrim = np.zeros((height, width, 4), dtype=np.uint8)
    scrim[..., 3] = scrim_alpha[:, None].astype(np.uint8)
    overlay = Image.alpha_composite(overlay, Image.fromarray(scrim, mode="RGBA"))

    probe = ImageDraw.Draw(overlay)
    max_width = int(width * 0.84)
    upper_title = title.strip().upper()
    font, lines, size = _fit_title_font(
        probe,
        registry,
        upper_title,
        max_width=max_width,
        start_size=int(height * 0.105),
        min_size=22,
        tracking=4,
    )

    line_step = int(size * 1.18)
    block_height = len(lines) * line_step - (line_step - size)
    bottom_anchor = height - bar - 26
    sub_y = bottom_anchor - 20
    title_start_y = sub_y - block_height - 14

    poster_accent = palette.secondary_accent if palette.is_light else palette.accent
    poster_text = (250, 250, 252, 255) if palette.is_light else palette.text_color
    poster_sub = (220, 224, 232, 235) if palette.is_light else palette.subtitle_color
    poster_glow = (*poster_accent, 95)

    _draw_accent_rule(overlay, title_start_y - 16, 78, poster_accent, alpha=220, width=3)
    overlay = _draw_glowing_lines(
        overlay,
        lines,
        font=font,
        tracking=4,
        start_y=title_start_y,
        line_step=line_step,
        text_color=poster_text,
        glow_color=poster_glow,
        glow_radius=6.0,
        is_light=False,
    )

    sub_font = registry.body(max(12, int(height * 0.032)))
    sub_draw = ImageDraw.Draw(overlay)
    _draw_tracked_text(
        sub_draw,
        width // 2,
        sub_y,
        subtitle.strip().upper(),
        sub_font,
        poster_sub,
        tracking=3,
    )

    return _apply_letterbox(overlay)
