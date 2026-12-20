"""Partial regenerate write-back — CAP-REGEN (+ CAP-REGEN-09 另存新变体).

On success: upsert AudioAsset (checksum/revision change) on target variant.
On failure: leave existing assets untouched (caller must not write until bytes ready).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from ..adapter import run_capability
from ..adapter.providers import mureka as mureka_provider
from ..adapter.providers import musicgen_local as musicgen_provider
from ..models import AudioAsset, Project, Variant
from .assets import asset_to_dict, upsert_asset_bytes


def snapshot_checksums(
    db: Session, project_id: int, variant_id: int | None = None
) -> dict[str, str]:
    q = db.query(AudioAsset).filter(AudioAsset.project_id == project_id)
    if variant_id is not None:
        q = q.filter(AudioAsset.variant_id == variant_id)
    return {f"{a.role}:{a.variant_id}": a.checksum or "" for a in q.all()}


def regenerate(
    db: Session,
    *,
    project_id: int,
    payload: dict[str, Any],
    config: dict[str, Any],
    runtime: str = "cloud",
) -> dict[str, Any]:
    """Call music provider then write selected roles. Raises on provider error; no partial write."""
    source_variant_id = payload.get("variant_id")
    save_as_new = bool(payload.get("save_as_new_variant"))

    # Snapshot entire project for drift checks when saving as new (old must not change)
    before_all = snapshot_checksums(db, project_id)
    before = snapshot_checksums(db, project_id, source_variant_id)

    result = run_capability(
        "audio.generate",
        {
            "brief": payload.get("brief") or payload.get("prompt") or "",
            "lyrics": payload.get("lyrics") or "",
            "instrumental": payload.get("mode") == "audio",
            "model": payload.get("model"),
            "seed": payload.get("seed"),
        },
        runtime,
        str(payload.get("model") or runtime),
        config,
    )
    if not result.get("ok"):
        code = str(result.get("code") or "PROVIDER_FAILED")
        msg = str(result.get("message") or "重生失败")
        rid = str(result.get("provider_request_id") or "")
        if str(result.get("source") or "").startswith("musicgen"):
            raise musicgen_provider.MusicGenLocalError(code, msg, rid)
        raise mureka_provider.MurekaError(code, msg, rid)

    artifacts = result.get("artifacts") or []
    if not artifacts:
        raise mureka_provider.MurekaError("PROVIDER_NO_AUDIO", "无 artifacts")

    stems = payload.get("stems") or {}
    roles = [k for k, v in stems.items() if v] or ["master"]
    if "master" not in roles:
        roles = ["master", *roles]

    art = artifacts[0]
    data = art.get("bytes")
    if not data:
        raise mureka_provider.MurekaError("PROVIDER_NO_AUDIO", "空字节")

    target_variant_id = source_variant_id
    new_variant: Variant | None = None
    if save_as_new:
        p = db.get(Project, project_id)
        name = str(payload.get("new_variant_name") or "").strip() or "重生另存"
        new_variant = Variant(
            project_id=project_id,
            name=name,
            parent_id=source_variant_id or (p.current_variant_id if p else None),
        )
        db.add(new_variant)
        db.flush()
        target_variant_id = new_variant.id
        if payload.get("activate_new_variant") and p:
            p.current_variant_id = new_variant.id

    stored = []
    for role in roles:
        row = upsert_asset_bytes(
            db,
            project_id=project_id,
            variant_id=target_variant_id,
            role=role,
            data=data,
            fmt=str(art.get("format") or "wav"),
            duration_ms=art.get("duration_ms"),
        )
        stored.append(asset_to_dict(row))

    if save_as_new:
        after_all = snapshot_checksums(db, project_id)
        for key, chk in before_all.items():
            if after_all.get(key) != chk:
                raise mureka_provider.MurekaError(
                    "REGEN_CHECKSUM_DRIFT",
                    f"另存模式下原资产被改写: {key}",
                )
    else:
        after = snapshot_checksums(db, project_id, source_variant_id)
        for key, chk in before.items():
            role = key.split(":", 1)[0]
            if role not in roles and after.get(key) != chk:
                raise mureka_provider.MurekaError("REGEN_CHECKSUM_DRIFT", f"未选轨被改写: {role}")

    db.commit()

    out: dict[str, Any] = {
        "ok": True,
        "source": result.get("source"),
        "provider_request_id": result.get("provider_request_id"),
        "trace_id": result.get("trace_id"),
        "assets": stored,
        "raw_meta": result.get("raw_meta"),
        "scope": payload.get("scope"),
        "mode": payload.get("mode"),
        "save_as_new_variant": save_as_new,
        "variant_id": target_variant_id,
    }
    if new_variant is not None:
        out["new_variant_id"] = new_variant.id
        out["new_variant_name"] = new_variant.name
    return out
