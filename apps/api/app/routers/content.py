import json
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, require_membership, require_project_lock
from ..models import FormDoc, LexiconEntry, LyricsDoc, MidiDoc, Project, SyncDraft, User, UserSettings, Variant
from ..services.export_zip import build_export_zip, build_manifest
from ..services.midi_smf import build_midi_bytes

router = APIRouter(tags=["content"])


class LyricsPut(BaseModel):
    sections: list[dict] = Field(default_factory=list)


class FormPut(BaseModel):
    sections: list[dict] = Field(default_factory=list)


class MidiPut(BaseModel):
    content: dict = Field(default_factory=dict)


class LexiconIn(BaseModel):
    kind: str
    term: str
    body: str = ""


class LexiconImportIn(BaseModel):
    csv_text: str = ""


class VariantIn(BaseModel):
    name: str


class MergeIn(BaseModel):
    a_id: int
    b_id: int
    picks: list[dict]
    name: str = "合并变体"


class SyncIn(BaseModel):
    base_revision: int
    changes: dict


class ResolveIn(BaseModel):
    resolutions: list[dict]


class SettingsIn(BaseModel):
    export_format: str = "wav_mp3"
    export_bitrate: str = "192k"
    volume: int = 72


class PreferencesIn(BaseModel):
    listen_theme: str = "studio-dark"


LISTEN_THEMES = frozenset({"studio-dark", "listen-glow"})


@router.get("/projects/{project_id}/lyrics")
def get_lyrics(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    doc = db.query(LyricsDoc).filter(LyricsDoc.project_id == project_id).first()
    return {"sections": json.loads(doc.content_json) if doc else []}


@router.put("/projects/{project_id}/lyrics")
def put_lyrics(
    project_id: int,
    body: LyricsPut,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "editor")
    require_project_lock(project_id, user, db)
    doc = db.query(LyricsDoc).filter(LyricsDoc.project_id == project_id).first()
    if not doc:
        doc = LyricsDoc(project_id=project_id)
        db.add(doc)
    doc.content_json = json.dumps(body.sections, ensure_ascii=False)
    db.commit()
    return {"ok": True}


@router.get("/projects/{project_id}/form")
def get_form(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    doc = db.query(FormDoc).filter(FormDoc.project_id == project_id).first()
    return {"sections": json.loads(doc.content_json) if doc else []}


@router.put("/projects/{project_id}/form")
def put_form(
    project_id: int,
    body: FormPut,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "editor")
    require_project_lock(project_id, user, db)
    sections = body.sections or []
    for s in sections:
        if not isinstance(s, dict) or not str(s.get("label") or "").strip():
            raise HTTPException(
                status_code=400,
                detail={"code": "FORM_INVALID", "message": "每段须含 label"},
            )
        if "bars" in s and s.get("bars") is not None:
            try:
                bars = int(s["bars"])
            except (TypeError, ValueError):
                raise HTTPException(
                    status_code=400,
                    detail={"code": "FORM_INVALID", "message": "bars 须为整数"},
                ) from None
            if bars < 1:
                raise HTTPException(
                    status_code=400,
                    detail={"code": "FORM_INVALID", "message": "段长须 ≥ 1"},
                )
            s["bars"] = bars
    doc = db.query(FormDoc).filter(FormDoc.project_id == project_id).first()
    if not doc:
        doc = FormDoc(project_id=project_id)
        db.add(doc)
    doc.content_json = json.dumps(sections, ensure_ascii=False)
    db.commit()
    return {"ok": True}


def _midi_kind(kind: str) -> str:
    k = (kind or "").strip().lower()
    if k not in ("harmony", "melody"):
        raise HTTPException(status_code=400, detail="kind 须为 harmony|melody")
    return k


@router.get("/projects/{project_id}/midi/{kind}")
def get_midi(
    project_id: int,
    kind: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    k = _midi_kind(kind)
    doc = (
        db.query(MidiDoc)
        .filter(MidiDoc.project_id == project_id, MidiDoc.kind == k)
        .first()
    )
    if not doc:
        return {"kind": k, "format": "midi_json", "content": {}}
    try:
        content = json.loads(doc.content_json or "{}")
    except json.JSONDecodeError:
        content = {}
    return {"kind": k, "format": doc.format or "midi_json", "content": content}


@router.put("/projects/{project_id}/midi/{kind}")
def put_midi(
    project_id: int,
    kind: str,
    body: MidiPut,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "editor")
    require_project_lock(project_id, user, db)
    k = _midi_kind(kind)
    content = body.content or {}
    if not isinstance(content, dict):
        raise HTTPException(
            status_code=400,
            detail={"code": "HARMONY_INVALID" if k == "harmony" else "MELODY_INVALID", "message": "content 须为对象"},
        )
    if k == "harmony":
        chords = content.get("chords")
        if chords is not None and not isinstance(chords, list):
            raise HTTPException(
                status_code=400,
                detail={"code": "HARMONY_INVALID", "message": "chords 须为数组"},
            )
        if not chords and not str(content.get("harmony") or content.get("progression") or "").strip():
            raise HTTPException(
                status_code=400,
                detail={"code": "HARMONY_INVALID", "message": "须提供 chords 或 harmony 字符串"},
            )
    else:
        notes = content.get("notes")
        if notes is not None and not isinstance(notes, list):
            raise HTTPException(
                status_code=400,
                detail={"code": "MELODY_INVALID", "message": "notes 须为数组"},
            )
        if not notes:
            raise HTTPException(
                status_code=400,
                detail={"code": "MELODY_INVALID", "message": "notes 不能为空"},
            )
        for n in notes:
            if not isinstance(n, dict):
                raise HTTPException(
                    status_code=400,
                    detail={"code": "MELODY_INVALID", "message": "note 须为对象"},
                )
            dur = n.get("duration")
            if dur is not None:
                try:
                    if float(dur) <= 0:
                        raise HTTPException(
                            status_code=400,
                            detail={"code": "MELODY_INVALID", "message": "duration 须 > 0"},
                        )
                except (TypeError, ValueError) as e:
                    raise HTTPException(
                        status_code=400,
                        detail={"code": "MELODY_INVALID", "message": "duration 无效"},
                    ) from e

    # validate mid can be built before commit (preserve old on failure)
    try:
        mid = build_midi_bytes(k, content)
        if not mid or len(mid) < 16:
            raise ValueError("empty")
    except Exception as e:  # noqa: BLE001
        raise HTTPException(
            status_code=400,
            detail={"code": "MIDI_WRITE_FAILED", "message": str(e)[:160]},
        ) from e

    doc = (
        db.query(MidiDoc)
        .filter(MidiDoc.project_id == project_id, MidiDoc.kind == k)
        .first()
    )
    if not doc:
        doc = MidiDoc(project_id=project_id, kind=k, format="midi_json")
        db.add(doc)
    doc.format = "midi_json"
    doc.content_json = json.dumps(content, ensure_ascii=False)
    db.commit()
    return {"ok": True, "kind": k}


@router.get("/projects/{project_id}/midi/{kind}/export.mid")
def export_midi(
    project_id: int,
    kind: str,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    k = _midi_kind(kind)
    doc = (
        db.query(MidiDoc)
        .filter(MidiDoc.project_id == project_id, MidiDoc.kind == k)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="尚无该 MIDI 资产")
    try:
        content = json.loads(doc.content_json or "{}")
        data = build_midi_bytes(k, content)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(
            status_code=500,
            detail={"code": "MIDI_WRITE_FAILED", "message": str(e)[:160]},
        ) from e
    if len(data) < 16:
        raise HTTPException(
            status_code=500,
            detail={"code": "MIDI_WRITE_FAILED", "message": "empty midi"},
        )
    return StreamingResponse(
        BytesIO(data),
        media_type="audio/midi",
        headers={"Content-Disposition": f'attachment; filename="{k}.mid"'},
    )


@router.get("/lyrics/search")
def search_lyrics(
    workspace_id: int,
    q: str = "",
    scope: str = "workspace",
    project_id: int | None = None,
    page: int = 1,
    limit: int = 20,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """CAP-LYRIC-SEARCH — own workspace lyrics only; no partner scrape."""
    require_membership(workspace_id, user, db, "viewer")
    qn = (q or "").strip()
    if not qn:
        raise HTTPException(
            status_code=400,
            detail={"code": "QUERY_EMPTY", "message": "请输入关键词"},
        )
    limit = max(1, min(int(limit or 20), 50))
    page = max(1, int(page or 1))
    projects = db.query(Project).filter(Project.workspace_id == workspace_id).all()
    if scope == "project":
        if not project_id:
            raise HTTPException(status_code=400, detail="scope=project 需要 project_id")
        projects = [p for p in projects if p.id == project_id]
    pid_map = {p.id: p.name for p in projects}
    if not pid_map:
        return {"items": [], "total": 0, "page": page, "limit": limit}

    docs = (
        db.query(LyricsDoc)
        .filter(LyricsDoc.project_id.in_(list(pid_map.keys())))
        .all()
    )
    hits: list[dict] = []
    q_lower = qn.lower()
    for doc in docs:
        try:
            sections = json.loads(doc.content_json or "[]")
        except json.JSONDecodeError:
            sections = []
        if not isinstance(sections, list):
            continue
        for idx, sec in enumerate(sections):
            if not isinstance(sec, dict):
                continue
            text = str(sec.get("text") or "")
            section = str(sec.get("section") or f"段{idx + 1}")
            if q_lower not in text.lower() and q_lower not in section.lower():
                continue
            # snippet around first match
            pos = text.lower().find(q_lower)
            if pos < 0:
                snippet = text[:80]
            else:
                start = max(0, pos - 12)
                snippet = text[start : start + 80]
            hits.append(
                {
                    "project_id": doc.project_id,
                    "project_name": pid_map.get(doc.project_id, ""),
                    "section": section,
                    "section_index": idx,
                    "snippet": snippet,
                    "track_id": None,
                }
            )
    total = len(hits)
    start = (page - 1) * limit
    return {
        "items": hits[start : start + limit],
        "total": total,
        "page": page,
        "limit": limit,
    }


@router.get("/workspaces/{workspace_id}/lexicons")
def list_lexicons(
    workspace_id: int,
    kind: str = "",
    q: str = "",
    limit: int = 50,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    query = db.query(LexiconEntry).filter(LexiconEntry.workspace_id == workspace_id)
    if kind:
        if kind not in ("rhyme", "imagery", "genre", "prompt"):
            raise HTTPException(
                status_code=400,
                detail={"code": "KIND_INVALID", "message": "kind 无效"},
            )
        query = query.filter(LexiconEntry.kind == kind)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(LexiconEntry.term.like(like) | LexiconEntry.body.like(like))
    limit = max(1, min(int(limit or 50), 100))
    rows = query.order_by(LexiconEntry.id.desc()).limit(limit).all()
    return [
        {"id": r.id, "kind": r.kind, "term": r.term, "body": r.body}
        for r in rows
    ]


@router.post("/workspaces/{workspace_id}/lexicons")
def create_lexicon(
    workspace_id: int,
    body: LexiconIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    m = require_membership(workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "LEXICON_FORBIDDEN", "message": "Viewer 不可编辑词库"},
        )
    if body.kind not in ("rhyme", "imagery", "genre", "prompt"):
        raise HTTPException(
            status_code=400,
            detail={"code": "KIND_INVALID", "message": "kind 无效"},
        )
    if not body.term.strip():
        raise HTTPException(
            status_code=400,
            detail={"code": "TERM_EMPTY", "message": "term 不能为空"},
        )
    row = LexiconEntry(
        workspace_id=workspace_id,
        kind=body.kind,
        term=body.term.strip(),
        body=body.body or "",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "kind": row.kind, "term": row.term, "body": row.body}


class LexiconPatch(BaseModel):
    term: str | None = None
    body: str | None = None
    kind: str | None = None


@router.patch("/workspaces/{workspace_id}/lexicons/{entry_id}")
def patch_lexicon(
    workspace_id: int,
    entry_id: int,
    body: LexiconPatch,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    m = require_membership(workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "LEXICON_FORBIDDEN", "message": "Viewer 不可编辑词库"},
        )
    row = (
        db.query(LexiconEntry)
        .filter(LexiconEntry.id == entry_id, LexiconEntry.workspace_id == workspace_id)
        .first()
    )
    if not row:
        raise HTTPException(
            status_code=404,
            detail={"code": "LEXICON_NOT_FOUND", "message": "词条不存在"},
        )
    if body.kind is not None:
        if body.kind not in ("rhyme", "imagery", "genre", "prompt"):
            raise HTTPException(
                status_code=400,
                detail={"code": "KIND_INVALID", "message": "kind 无效"},
            )
        row.kind = body.kind
    if body.term is not None:
        if not body.term.strip():
            raise HTTPException(
                status_code=400,
                detail={"code": "TERM_EMPTY", "message": "term 不能为空"},
            )
        row.term = body.term.strip()
    if body.body is not None:
        row.body = body.body
    db.commit()
    return {"id": row.id, "kind": row.kind, "term": row.term, "body": row.body}


@router.delete("/workspaces/{workspace_id}/lexicons/{entry_id}")
def delete_lexicon(
    workspace_id: int,
    entry_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    m = require_membership(workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "LEXICON_FORBIDDEN", "message": "Viewer 不可编辑词库"},
        )
    row = (
        db.query(LexiconEntry)
        .filter(LexiconEntry.id == entry_id, LexiconEntry.workspace_id == workspace_id)
        .first()
    )
    if not row:
        raise HTTPException(
            status_code=404,
            detail={"code": "LEXICON_NOT_FOUND", "message": "词条不存在"},
        )
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.post("/workspaces/{workspace_id}/lexicons/import")
def import_lexicons(
    workspace_id: int,
    body: LexiconImportIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Wave9 CAP-LEXICON-CSV — batch import; duplicate kind+term = skip fail."""
    m = require_membership(workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "LEXICON_FORBIDDEN", "message": "Viewer 不可导入词库"},
        )
    raw = (body.csv_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not raw:
        raise HTTPException(
            status_code=400,
            detail={"code": "CSV_INVALID", "message": "空文件"},
        )
    lines = [ln for ln in raw.split("\n") if ln.strip() != ""]
    if not lines:
        raise HTTPException(
            status_code=400,
            detail={"code": "CSV_INVALID", "message": "空文件"},
        )
    header = [c.strip().lower() for c in lines[0].split(",")]
    need = {"kind", "term", "body"}
    if not need.issubset(set(header)):
        raise HTTPException(
            status_code=400,
            detail={"code": "CSV_INVALID", "message": "表头须含 kind,term,body"},
        )
    ki, ti, bi = header.index("kind"), header.index("term"), header.index("body")
    data_lines = lines[1:]
    if len(data_lines) > 500:
        raise HTTPException(
            status_code=400,
            detail={"code": "CSV_TOO_LARGE", "message": "超过 500 行上限"},
        )
    ok_count = 0
    failures: list[dict] = []
    for i, ln in enumerate(data_lines, start=2):
        parts = [p.strip() for p in ln.split(",")]
        while len(parts) < len(header):
            parts.append("")
        kind = (parts[ki] if ki < len(parts) else "").strip().lower()
        term = (parts[ti] if ti < len(parts) else "").strip()
        body_t = (parts[bi] if bi < len(parts) else "").strip()
        if kind not in ("rhyme", "imagery", "genre", "prompt"):
            failures.append({"line": i, "reason": "KIND_INVALID"})
            continue
        if not term:
            failures.append({"line": i, "reason": "TERM_EMPTY"})
            continue
        exists = (
            db.query(LexiconEntry)
            .filter(
                LexiconEntry.workspace_id == workspace_id,
                LexiconEntry.kind == kind,
                LexiconEntry.term == term,
            )
            .first()
        )
        if exists:
            failures.append({"line": i, "reason": "CSV_DUPLICATE"})
            continue
        db.add(
            LexiconEntry(
                workspace_id=workspace_id,
                kind=kind,
                term=term,
                body=body_t,
            )
        )
        ok_count += 1
    db.commit()
    return {
        "ok_count": ok_count,
        "fail_count": len(failures),
        "failures": failures,
    }


@router.get("/projects/{project_id}/variants")
def list_variants(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    rows = (
        db.query(Variant)
        .filter(Variant.project_id == project_id)
        .order_by(Variant.id.asc())
        .all()
    )
    return [
        {
            "index": i,
            "id": v.id,
            "name": v.name,
            "starred": v.starred,
            "parent_id": v.parent_id,
            "is_current": v.id == p.current_variant_id,
            "created_at": v.created_at.isoformat() if v.created_at else "",
        }
        for i, v in enumerate(rows, start=1)
    ]


@router.post("/projects/{project_id}/variants")
def create_variant(
    project_id: int,
    body: VariantIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "editor")
    require_project_lock(project_id, user, db)
    v = Variant(project_id=project_id, name=body.name, parent_id=p.current_variant_id)
    db.add(v)
    db.commit()
    db.refresh(v)
    return {"id": v.id}


@router.post("/projects/{project_id}/variants/{variant_id}/activate")
def activate_variant(
    project_id: int,
    variant_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    v = db.get(Variant, variant_id)
    if not p or not v or v.project_id != project_id:
        raise HTTPException(status_code=404, detail="变体不存在")
    require_membership(p.workspace_id, user, db, "editor")
    require_project_lock(project_id, user, db)
    p.current_variant_id = v.id
    db.commit()
    return {"ok": True, "current_variant_id": v.id}


@router.post("/projects/{project_id}/variants/merge")
def merge_variants(
    project_id: int,
    body: MergeIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    from ..services import variant_merge as merge_svc

    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    m = require_membership(p.workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(
            status_code=403,
            detail={"code": "MERGE_FORBIDDEN", "message": "Viewer 不可合并"},
        )
    require_project_lock(project_id, user, db)
    try:
        v = merge_svc.merge_variants(
            db,
            project=p,
            a_id=body.a_id,
            b_id=body.b_id,
            picks=body.picks,
            name=body.name,
        )
    except merge_svc.MergeError as e:
        raise HTTPException(
            status_code=e.status,
            detail={"code": e.code, "message": e.message},
        ) from e
    snap = {}
    try:
        snap = json.loads(v.snapshot_json or "{}")
    except json.JSONDecodeError:
        snap = {}
    return {"id": v.id, "name": v.name, "snapshot": snap}


@router.get("/projects/{project_id}/merge/keys")
def merge_keys(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    """Track roles + form section labels for MergePanel."""
    from ..services import variant_merge as merge_svc

    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    sections = merge_svc.form_section_labels(db, project_id)
    return {
        "track_roles": sorted(merge_svc.TRACK_ROLES),
        "sections": sections,
    }


@router.post("/projects/{project_id}/sync")
def sync_project(
    project_id: int,
    body: SyncIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "editor")
    if body.base_revision != p.revision:
        # Build field/segment conflict list
        conflicts = []
        for key, local_val in body.changes.items():
            conflicts.append(
                {
                    "key": key,
                    "local": local_val,
                    "cloud": getattr(p, key, None) if hasattr(p, key) else f"cloud:{key}",
                    "type": "field" if key in ("bpm", "name", "key", "style") else "segment",
                }
            )
        if not conflicts:
            conflicts = [
                {
                    "key": "name",
                    "local": body.changes.get("name", p.name + "_local"),
                    "cloud": p.name,
                    "type": "field",
                }
            ]
        draft = SyncDraft(
            project_id=project_id,
            user_id=user.id,
            base_revision=body.base_revision,
            change_json=json.dumps(body.changes, ensure_ascii=False),
        )
        db.add(draft)
        db.commit()
        return {"status": "conflict", "conflicts": conflicts, "draft_id": draft.id}
    # apply
    if "name" in body.changes:
        p.name = str(body.changes["name"])
    if "bpm" in body.changes:
        p.bpm = int(body.changes["bpm"])
    p.revision += 1
    db.commit()
    return {"status": "ok", "revision": p.revision}


@router.post("/projects/{project_id}/sync/resolve")
def resolve_sync(
    project_id: int,
    body: ResolveIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "editor")
    if not body.resolutions:
        raise HTTPException(status_code=400, detail="请逐项选择保留")
    for item in body.resolutions:
        if "choice" not in item:
            raise HTTPException(status_code=400, detail="存在未选择项")
        if item.get("key") == "bpm" and item["choice"] == "local":
            p.bpm = int(item.get("value", p.bpm))
        if item.get("key") == "name" and item["choice"] == "local":
            p.name = str(item.get("value", p.name))
    p.revision += 1
    db.commit()
    return {"status": "ok", "revision": p.revision}


def _user_export_format(db: Session, user: User) -> str:
    s = db.get(UserSettings, user.id)
    return (s.export_format if s else None) or "wav_mp3"


def _user_export_bitrate(db: Session, user: User) -> str:
    s = db.get(UserSettings, user.id)
    br = (getattr(s, "export_bitrate", None) if s else None) or "192k"
    br = str(br).strip().lower()
    return br if br in ("192k", "320k", "128k", "256k") else "192k"


@router.get("/projects/{project_id}/export/preview")
def export_preview(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    fmt = _user_export_format(db, user)
    br = _user_export_bitrate(db, user)
    return {
        "manifest": build_manifest(db, p, export_format=fmt, export_bitrate=br),
        "export_format": fmt,
        "export_bitrate": br,
    }


@router.post("/projects/{project_id}/export")
def export_project(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    fmt = _user_export_format(db, user)
    br = _user_export_bitrate(db, user)
    buf, _manifest = build_export_zip(db, p, export_format=fmt, export_bitrate=br)
    filename = f"project_{project_id}_daw_pack.zip"
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/settings/me")
def get_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.get(UserSettings, user.id)
    if not s:
        return {
            "export_format": "wav_mp3",
            "export_bitrate": "192k",
            "volume": 72,
            "theme": "dark",
            "listen_theme": "studio-dark",
        }
    return {
        "export_format": s.export_format,
        "export_bitrate": getattr(s, "export_bitrate", None) or "192k",
        "volume": s.volume,
        "theme": "dark",
        "listen_theme": s.listen_theme or "studio-dark",
    }


@router.put("/settings/me")
def put_settings(
    body: SettingsIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if body.volume < 0 or body.volume > 100:
        raise HTTPException(status_code=400, detail="音量非法，已回退")
    s = db.get(UserSettings, user.id)
    if not s:
        s = UserSettings(user_id=user.id)
        db.add(s)
    br = (body.export_bitrate or "192k").strip().lower()
    if br not in ("192k", "320k", "128k", "256k"):
        raise HTTPException(status_code=400, detail="码率非法")
    s.export_format = body.export_format
    s.export_bitrate = br
    s.volume = body.volume
    db.commit()
    return {"ok": True}


@router.get("/me/preferences")
def get_preferences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = db.get(UserSettings, user.id)
    theme = (s.listen_theme if s else None) or "studio-dark"
    return {"listen_theme": theme}


@router.patch("/me/preferences")
def patch_preferences(
    body: PreferencesIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if body.listen_theme not in LISTEN_THEMES:
        raise HTTPException(
            status_code=400,
            detail={"code": "THEME_INVALID", "message": "主题非法"},
        )
    s = db.get(UserSettings, user.id)
    if not s:
        s = UserSettings(user_id=user.id)
        db.add(s)
    s.listen_theme = body.listen_theme
    db.commit()
    return {"listen_theme": s.listen_theme}


@router.get("/about")
def about():
    from ..version import about_payload

    return about_payload()
