"""SQLite column migrate helpers (additive only)."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine


def ensure_job_claim_columns(engine: Engine) -> None:
    with engine.connect() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(jobs)")).fetchall()}
        if "claimed_by" not in cols:
            conn.execute(text("ALTER TABLE jobs ADD COLUMN claimed_by VARCHAR(120) DEFAULT ''"))
        if "claimed_at" not in cols:
            conn.execute(text("ALTER TABLE jobs ADD COLUMN claimed_at VARCHAR(64) DEFAULT ''"))
        conn.commit()


def ensure_track_lyrics_project_id(engine: Engine) -> None:
    with engine.connect() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(tracks)")).fetchall()}
        if cols and "lyrics_project_id" not in cols:
            conn.execute(text("ALTER TABLE tracks ADD COLUMN lyrics_project_id INTEGER"))
        if cols and "partner_track_id" not in cols:
            conn.execute(text("ALTER TABLE tracks ADD COLUMN partner_track_id VARCHAR(120) DEFAULT ''"))
        conn.commit()


def ensure_listen_theme_column(engine: Engine) -> None:
    with engine.connect() as conn:
        cols = {r[1] for r in conn.execute(text("PRAGMA table_info(user_settings)")).fetchall()}
        if cols and "listen_theme" not in cols:
            conn.execute(
                text("ALTER TABLE user_settings ADD COLUMN listen_theme VARCHAR(64) DEFAULT 'studio-dark'")
            )
        if cols and "export_bitrate" not in cols:
            conn.execute(
                text("ALTER TABLE user_settings ADD COLUMN export_bitrate VARCHAR(16) DEFAULT '192k'")
            )
        conn.commit()
