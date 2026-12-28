from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE clips (
    id TEXT PRIMARY KEY,
    key TEXT NOT NULL UNIQUE,
    theme TEXT NOT NULL,
    duration_seconds REAL NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL
);

CREATE TABLE clip_genres (
    clip_id TEXT NOT NULL,
    genre TEXT NOT NULL,
    PRIMARY KEY (clip_id, genre),
    FOREIGN KEY (clip_id) REFERENCES clips(id) ON DELETE CASCADE
);

CREATE INDEX idx_clip_genres_genre ON clip_genres(genre);

CREATE TABLE audio_tracks (
    id TEXT PRIMARY KEY,
    key TEXT NOT NULL UNIQUE,
    mood TEXT NOT NULL,
    title TEXT NOT NULL,
    duration_seconds REAL NOT NULL
);

CREATE TABLE audio_track_genres (
    track_id TEXT NOT NULL,
    genre TEXT NOT NULL,
    PRIMARY KEY (track_id, genre),
    FOREIGN KEY (track_id) REFERENCES audio_tracks(id) ON DELETE CASCADE
);

CREATE INDEX idx_audio_track_genres_genre ON audio_track_genres(genre);
"""


def import_catalog(source_json: Path, target_db: Path) -> tuple[int, int]:
    raw = json.loads(source_json.read_text(encoding="utf-8"))
    version = int(raw.get("version", 1))
    clips = sorted(raw.get("clips", []), key=lambda item: str(item["id"]))
    audio_tracks = sorted(raw.get("audioTracks", []), key=lambda item: str(item["id"]))

    target_db.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = target_db.with_suffix(".db.tmp")
    tmp_db.unlink(missing_ok=True)

    conn = sqlite3.connect(tmp_db)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL)
        conn.execute("INSERT INTO meta (key, value) VALUES (?, ?)", ("version", str(version)))

        for item in clips:
            clip_id = str(item["id"])
            conn.execute(
                """
                INSERT INTO clips (id, key, theme, duration_seconds, width, height)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    clip_id,
                    str(item["key"]),
                    str(item.get("theme", "")),
                    float(item.get("durationSeconds", 4.0)),
                    int(item.get("width", 854)),
                    int(item.get("height", 480)),
                ),
            )
            genres = sorted({str(g).strip().lower() for g in item.get("genres", []) if str(g).strip()})
            conn.executemany(
                "INSERT INTO clip_genres (clip_id, genre) VALUES (?, ?)",
                [(clip_id, genre) for genre in genres],
            )

        for item in audio_tracks:
            track_id = str(item["id"])
            conn.execute(
                """
                INSERT INTO audio_tracks (id, key, mood, title, duration_seconds)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    track_id,
                    str(item["key"]),
                    str(item.get("mood", "")),
                    str(item.get("title", "")),
                    float(item.get("durationSeconds", 12.0)),
                ),
            )
            genres = sorted({str(g).strip().lower() for g in item.get("genres", []) if str(g).strip()})
            conn.executemany(
                "INSERT INTO audio_track_genres (track_id, genre) VALUES (?, ?)",
                [(track_id, genre) for genre in genres],
            )

        conn.commit()
    finally:
        conn.close()

    tmp_db.replace(target_db)
    return len(clips), len(audio_tracks)


def main() -> None:
    parser = argparse.ArgumentParser(description="Import media-catalog.json into SQLite.")
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("../media-fetcher/media-pool/media-catalog.json"),
        help="Path to source media-catalog.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("assets/media_catalog.db"),
        help="Path to destination SQLite database",
    )
    args = parser.parse_args()

    clip_count, track_count = import_catalog(args.source, args.output)
    size_kb = args.output.stat().st_size / 1024
    print(
        f"Imported {clip_count} clips and {track_count} audio tracks "
        f"-> {args.output.resolve()} ({size_kb:.1f} KB)"
    )


if __name__ == "__main__":
    main()
