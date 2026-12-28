import pytest

from media_service.infrastructure.rendering.typography import (
    CardStyle,
    render_poster_overlay,
    render_title_card,
    resolve_palette,
)


def test_resolve_palette_varies_deterministically_across_seeds() -> None:
    styles = {resolve_palette(("Перформанс",), style_seed=f"42:{i}").style for i in range(40)}

    assert len(styles) >= 4
    first = resolve_palette(("Перформанс",), style_seed="99:7")
    second = resolve_palette(("Перформанс",), style_seed="99:7")
    assert first == second


@pytest.mark.parametrize("style", list(CardStyle))
def test_render_title_card_renders_all_styles(style: CardStyle) -> None:
    image = render_title_card(
        "НОЧНОЙ ГОРИЗОНТ",
        subtitle="2026 • БОЕВИК • ТРИЛЛЕР",
        style_override=style,
        grain_seed=42,
    )

    assert image.size == (854, 480)
    assert image.mode == "RGBA"


def test_render_title_card_is_deterministic_for_same_seed() -> None:
    first = render_title_card(
        "В ЭТОМ МАРТЕ",
        subtitle="2026 • ТРИЛЛЕР",
        style_seed="123:1",
        grain_seed=42,
    )
    second = render_title_card(
        "В ЭТОМ МАРТЕ",
        subtitle="2026 • ТРИЛЛЕР",
        style_seed="123:1",
        grain_seed=42,
    )

    assert first.tobytes() == second.tobytes()


def test_render_poster_overlay_has_transparent_middle_and_opaque_letterbox() -> None:
    overlay = render_poster_overlay(
        "Midnight Horizon",
        subtitle="2026 • SCI-FI",
        style_override=CardStyle.MINIMAL_LIGHT,
    )

    assert overlay.size == (854, 480)
    assert overlay.mode == "RGBA"
    assert overlay.getpixel((10, 5)) == (0, 0, 0, 255)
    _, _, _, alpha = overlay.getpixel((427, 120))
    assert alpha < 20
