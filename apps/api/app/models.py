from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(128))
    display_name: Mapped[str] = mapped_column(String(120), default="")


class Workspace(Base):
    __tablename__ = "workspaces"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("workspace_id", "user_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    role: Mapped[str] = mapped_column(String(20))  # owner|editor|viewer


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    bpm: Mapped[int] = mapped_column(Integer, default=120)
    key: Mapped[str] = mapped_column(String(16), default="Am")
    style: Mapped[str] = mapped_column(String(80), default="")
    current_variant_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class EditLock(Base):
    __tablename__ = "edit_locks"
    project_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user_email: Mapped[str] = mapped_column(String(255), default="")
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class Variant(Base):
    __tablename__ = "variants"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    starred: Mapped[bool] = mapped_column(Boolean, default=False)
    parent_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class LyricsDoc(Base):
    __tablename__ = "lyrics"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), unique=True)
    content_json: Mapped[str] = mapped_column(Text, default="[]")


class FormDoc(Base):
    """Wave6 · CAP-FORM — adopted song form / section timeline."""

    __tablename__ = "form_docs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), unique=True)
    content_json: Mapped[str] = mapped_column(Text, default="[]")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class MidiDoc(Base):
    """Wave6 · CAP-HARMONY/MELODY — midi_json assets (S-MIDI-01=B)."""

    __tablename__ = "midi_docs"
    __table_args__ = (UniqueConstraint("project_id", "kind"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))  # harmony|melody
    format: Mapped[str] = mapped_column(String(32), default="midi_json")
    content_json: Mapped[str] = mapped_column(Text, default="{}")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class LexiconEntry(Base):
    __tablename__ = "lexicon_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32))  # rhyme|imagery|genre|prompt
    term: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text, default="")


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    capability_id: Mapped[str] = mapped_column(String(64))
    runtime: Mapped[str] = mapped_column(String(32), default="cloud")
    model_id: Mapped[str] = mapped_column(String(120), default="")
    status: Mapped[str] = mapped_column(String(32), default="queued")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str] = mapped_column(String(64), default="")
    result_json: Mapped[str] = mapped_column(Text, default="{}")
    input_json: Mapped[str] = mapped_column(Text, default="{}")
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    claimed_by: Mapped[str] = mapped_column(String(120), default="")
    claimed_at: Mapped[str] = mapped_column(String(64), default="")


class RuntimeConfig(Base):
    __tablename__ = "runtime_configs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    runtime: Mapped[str] = mapped_column(String(32))  # cloud|local|nvidia.nim|nvidia.local
    config_json: Mapped[str] = mapped_column(Text, default="{}")
    healthy: Mapped[bool] = mapped_column(Boolean, default=False)
    last_latency_ms: Mapped[int] = mapped_column(Integer, default=0)


class AudioAsset(Base):
    __tablename__ = "audio_assets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    variant_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    role: Mapped[str] = mapped_column(String(32))  # master|drums|bass|vocals|other
    format: Mapped[str] = mapped_column(String(16), default="wav")
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    storage_key: Mapped[str] = mapped_column(String(512), default="")
    peaks_json: Mapped[str] = mapped_column(Text, default="")
    checksum: Mapped[str] = mapped_column(String(64), default="")
    ready: Mapped[bool] = mapped_column(Boolean, default=False)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Track(Base):
    """Listen-line library track (CAP-LIB) — generated / imported / partner:*."""

    __tablename__ = "tracks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    artist: Mapped[str] = mapped_column(String(120), default="")
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[str] = mapped_column(String(64), default="imported")  # generated|imported|partner:<id>
    media_path: Mapped[str] = mapped_column(String(512), default="")
    asset_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    partner_track_id: Mapped[str] = mapped_column(String(120), default="")
    checksum: Mapped[str] = mapped_column(String(64), default="")
    ready: Mapped[bool] = mapped_column(Boolean, default=False)
    lyrics_project_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class PartnerConfig(Base):
    """Wave8 · workspace partner open-platform config."""

    __tablename__ = "partner_configs"
    __table_args__ = (UniqueConstraint("workspace_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    provider_id: Mapped[str] = mapped_column(String(64), default="sandbox.demo")
    endpoint: Mapped[str] = mapped_column(String(512), default="")
    api_key: Mapped[str] = mapped_column(String(512), default="")
    lib_search: Mapped[bool] = mapped_column(Boolean, default=False)
    lyric_search: Mapped[bool] = mapped_column(Boolean, default=False)
    healthy: Mapped[bool] = mapped_column(Boolean, default=False)
    last_error_code: Mapped[str] = mapped_column(String(64), default="")
    last_probe_at: Mapped[str] = mapped_column(String(64), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class UserSettings(Base):
    __tablename__ = "user_settings"
    user_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    export_format: Mapped[str] = mapped_column(String(32), default="wav_mp3")
    export_bitrate: Mapped[str] = mapped_column(String(16), default="192k")
    volume: Mapped[int] = mapped_column(Integer, default=72)
    listen_theme: Mapped[str] = mapped_column(String(64), default="studio-dark")


class Playlist(Base):
    """Wave12 · CAP-PLAYLIST / SHARE — workspace-scoped playlist."""

    __tablename__ = "playlists"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    owner_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    visibility: Mapped[str] = mapped_column(String(32), default="private")  # private|workspace
    collab_mode: Mapped[str] = mapped_column(String(32), default="owner_edit")  # owner_edit|editors_edit
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class PlaylistItem(Base):
    __tablename__ = "playlist_items"
    __table_args__ = (UniqueConstraint("playlist_id", "position"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    playlist_id: Mapped[int] = mapped_column(ForeignKey("playlists.id"), index=True)
    track_id: Mapped[int] = mapped_column(ForeignKey("tracks.id"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)


class CreatePipeline(Base):
    """Wave15 · CAP-PIPE — multi-step create job."""

    __tablename__ = "create_pipelines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id"), index=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    status: Mapped[str] = mapped_column(String(32), default="queued")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    brief: Mapped[str] = mapped_column(Text, default="")
    goal_duration_sec: Mapped[int] = mapped_column(Integer, default=240)
    want_lyrics: Mapped[bool] = mapped_column(Boolean, default=True)
    skip_lyrics_if_unavailable: Mapped[bool] = mapped_column(Boolean, default=True)
    steps_json: Mapped[str] = mapped_column(Text, default="[]")
    segment_paths_json: Mapped[str] = mapped_column(Text, default="[]")
    segment_asset_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    master_asset_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lyrics_doc_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    track_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    error_code: Mapped[str] = mapped_column(String(64), default="")
    error_message: Mapped[str] = mapped_column(Text, default="")
    input_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class AlignDoc(Base):
    """Wave16 · CAP-ALIGN — lyric section ↔ form section map."""

    __tablename__ = "align_docs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), unique=True)
    content_json: Mapped[str] = mapped_column(Text, default="[]")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class SyncDraft(Base):
    __tablename__ = "sync_drafts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    base_revision: Mapped[int] = mapped_column(Integer)
    change_json: Mapped[str] = mapped_column(Text, default="{}")
