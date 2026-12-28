from pathlib import Path

from media_service.infrastructure.rendering.typography import (
    CardStyle,
    render_title_card,
)


def main() -> None:
    out_dir = Path("cache/preview/styles")
    out_dir.mkdir(parents=True, exist_ok=True)

    for idx, style in enumerate(CardStyle, start=1):
        img = render_title_card(
            "ВИНКС КЛУБ: ЭНЧАНТИКС",
            subtitle="2024 • ПЕРФОРМАНС • ВЕСТЕРН",
            style_override=style,
            grain_seed=idx,
            tracking=5,
        )
        path = out_dir / f"{idx:02d}_{style.value}.png"
        img.save(path)
        print(f"Saved: {path.resolve()}")


if __name__ == "__main__":
    main()
