"""Wave11 variant merge — configurable picks + asset binding (CAP-VARIANT-MERGE)."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from ..models import AudioAsset, FormDoc, Project, Variant
from .assets import resolve_asset_file, upsert_asset_bytes

TRACK_ROLES = {"master", "drums", "bass", "vocals", "other"}


class MergeError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        self.code = code
        self.message = message
        self.status = status
        super().__init__(message)


def _norm_source(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    if s in ("a", "b"):
        return s
    raise MergeError("MERGE_SOURCE_MISSING", "合并片段未指定来源 a|b")


def _is_track_key(key: str) -> bool:
    k = key.strip().lower()
    if k in TRACK_ROLES:
        return True
    if k.startswith("section:"):
        return False
    return False


def _find_ready_asset(
    db: Session,
    *,
    project_id: int,
    variant_id: int,
    role: str,
) -> AudioAsset | None:
    row = (
        db.query(AudioAsset)
        .filter(
            AudioAsset.project_id == project_id,
            AudioAsset.variant_id == variant_id,
            AudioAsset.role == role,
            AudioAsset.ready.is_(True),
        )
        .first()
    )
    if row:
        return row
    # project-level fallback (legacy assets without variant)
    return (
        db.query(AudioAsset)
        .filter(
            AudioAsset.project_id == project_id,
            AudioAsset.variant_id.is_(None),
            AudioAsset.role == role,
            AudioAsset.ready.is_(True),
        )
        .first()
    )


def form_section_labels(db: Session, project_id: int) -> list[str]:
    doc = db.query(FormDoc).filter(FormDoc.project_id == project_id).first()
    if not doc or not doc.content_json:
        return []
    try:
        sections = json.loads(doc.content_json)
    except json.JSONDecodeError:
        return []
    out: list[str] = []
    for s in sections or []:
        if isinstance(s, dict):
            lab = str(s.get("label") or "").strip()
            if lab:
                out.append(lab)
    return out


def merge_variants(
    db: Session,
    *,
    project: Project,
    a_id: int,
    b_id: int,
    picks: list[dict],
    name: str = "合并变体",
) -> Variant:
    if not picks:
        raise MergeError("MERGE_PICKS_EMPTY", "合并片段未指定来源")

    va = db.get(Variant, a_id)
    vb = db.get(Variant, b_id)
    if not va or va.project_id != project.id or not vb or vb.project_id != project.id:
        raise MergeError("MERGE_SOURCE_MISSING", "变体 A/B 不存在或不属于本工程", 404)

    normalized: list[dict] = []
    for pick in picks:
        if not isinstance(pick, dict):
            raise MergeError("MERGE_SOURCE_MISSING", "pick 格式无效")
        key = str(pick.get("key") or "").strip()
        if not key:
            raise MergeError("MERGE_SOURCE_MISSING", "pick 缺少 key")
        if "source" not in pick:
            raise MergeError("MERGE_SOURCE_MISSING", "合并片段未指定来源")
        src = _norm_source(pick.get("source"))
        normalized.append({"key": key, "source": src})

    # readiness for track roles
    for pick in normalized:
        key = pick["key"]
        role = key.lower()
        if not _is_track_key(key):
            continue
        vid = a_id if pick["source"] == "a" else b_id
        asset = _find_ready_asset(db, project_id=project.id, variant_id=vid, role=role)
        if not asset:
            raise MergeError(
                "MERGE_SOURCE_NOT_READY",
                f"{pick['source'].upper()}.{role} 未就绪",
                409,
            )

    v = Variant(
        project_id=project.id,
        name=(name or "合并变体").strip() or "合并变体",
        parent_id=a_id,
        snapshot_json=json.dumps(
            {"merge": {"a": a_id, "b": b_id, "picks": normalized}},
            ensure_ascii=False,
        ),
    )
    db.add(v)
    db.flush()

    # copy track assets into new variant
    for pick in normalized:
        key = pick["key"]
        role = key.lower()
        if not _is_track_key(key):
            continue
        vid = a_id if pick["source"] == "a" else b_id
        src_asset = _find_ready_asset(db, project_id=project.id, variant_id=vid, role=role)
        if not src_asset:
            continue
        path = resolve_asset_file(src_asset)
        if not path or not path.is_file():
            db.rollback()
            raise MergeError("MERGE_SOURCE_NOT_READY", f"{role} 媒体文件缺失", 409)
        data = path.read_bytes()
        upsert_asset_bytes(
            db,
            project_id=project.id,
            variant_id=v.id,
            role=role,
            data=data,
            fmt=src_asset.format or "wav",
            duration_ms=src_asset.duration_ms or 0,
        )

    db.commit()
    db.refresh(v)
    return v
