"""Wave15/16 create routes — pipelines + studio pack."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, require_membership
from ..models import CreatePipeline, Project, User
from ..services import create_pipeline as pipe
from ..services import create_studio as studio

router = APIRouter(tags=["create"])


def _err(code: str, message: str, status: int = 400) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


class PipelineIn(BaseModel):
    project_id: int
    brief: str
    goal_duration_sec: int | None = None
    duration_mode: str = "auto"  # auto | explicit
    want_lyrics: bool = True
    skip_lyrics_if_unavailable: bool = True
    want_vocals: bool = False
    constraints: dict | None = None
    key: str | None = None
    bpm: int | None = None
    groove: str | None = None


class TitleSuggestIn(BaseModel):
    brief: str


class TitleAdoptIn(BaseModel):
    project_id: int
    title: str
    theme_line: str = ""


class CreativePatchIn(BaseModel):
    key: str | None = None
    bpm: int | None = None
    groove_id: str | None = None


class DriveIn(BaseModel):
    project_id: int
    include_form: bool = True
    include_harmony: bool = True
    include_melody: bool = True
    key: str | None = None
    bpm: int | None = None
    groove: str | None = None


class AlignIn(BaseModel):
    lyrics_doc_id: int | None = None
    form_id: int | None = None
    mappings: list[dict] = Field(default_factory=list)


class ArrangeIn(BaseModel):
    project_id: int
    layers: list[str] = Field(default_factory=lambda: ["drums", "bass", "lead"])
    brief: str
    constraints: dict | None = None


class VocalIn(BaseModel):
    project_id: int
    brief: str = ""
    lyrics_doc_id: int | None = None


@router.post("/workspaces/{workspace_id}/create/pipelines")
def start_pipeline(
    workspace_id: int,
    body: PipelineIn,
    background_tasks: BackgroundTasks,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    mode = (body.duration_mode or "auto").strip().lower()
    if mode not in ("auto", "explicit"):
        mode = "auto"
    extra: dict = {
        "want_vocals": bool(body.want_vocals),
        "duration_mode": mode,
        "duration_enforce": mode == "explicit",
    }
    if body.goal_duration_sec is not None:
        extra["goal_duration_sec"] = body.goal_duration_sec
    if body.constraints:
        extra["constraints"] = body.constraints
    if body.key:
        extra["key"] = body.key
    if body.bpm is not None:
        extra["bpm"] = body.bpm
    if body.groove:
        extra["groove"] = body.groove
    try:
        row = pipe.create_pipeline(
            db,
            workspace_id=workspace_id,
            project_id=body.project_id,
            brief=body.brief,
            goal_duration_sec=body.goal_duration_sec,
            want_lyrics=body.want_lyrics,
            skip_lyrics_if_unavailable=body.skip_lyrics_if_unavailable,
            input_extra=extra,
        )
    except ValueError as e:
        code = str(e)
        raise _err(code, code, 400 if "EMPTY" in code or "NOT_FOUND" in code or "REQUIRED" in code else 400) from e
    background_tasks.add_task(pipe.run_pipeline, row.id)
    return {"pipeline_id": row.id, "status": row.status}


@router.get("/create/pipelines/{pipeline_id}")
def get_pipeline(
    pipeline_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    row = db.get(CreatePipeline, pipeline_id)
    if not row:
        raise _err("PIPE_NOT_FOUND", "流水线不存在", 404)
    require_membership(row.workspace_id, user, db, "viewer")
    return pipe.pipeline_to_dict(row)


@router.post("/create/pipelines/{pipeline_id}/cancel")
def cancel_pipeline(
    pipeline_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    row = db.get(CreatePipeline, pipeline_id)
    if not row:
        raise _err("PIPE_NOT_FOUND", "流水线不存在", 404)
    require_membership(row.workspace_id, user, db, "editor")
    try:
        row = pipe.cancel_pipeline(db, pipeline_id)
    except ValueError as e:
        raise _err(str(e), str(e), 404) from e
    return {"ok": True, "status": row.status, "error_code": row.error_code or None}


@router.post("/workspaces/{workspace_id}/create/title/suggest")
def title_suggest(
    workspace_id: int,
    body: TitleSuggestIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    try:
        return studio.suggest_title(body.brief)
    except ValueError as e:
        raise _err(str(e), "brief 不能为空", 400) from e


@router.post("/workspaces/{workspace_id}/create/title/adopt")
def title_adopt(
    workspace_id: int,
    body: TitleAdoptIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    p = db.get(Project, body.project_id)
    if not p or p.workspace_id != workspace_id:
        raise _err("PIPE_PROJECT_NOT_FOUND", "工程不存在", 404)
    try:
        p = studio.adopt_title(db, project_id=body.project_id, title=body.title, theme_line=body.theme_line)
    except ValueError as e:
        raise _err(str(e), str(e), 400) from e
    return {"id": p.id, "name": p.name, "style": p.style, "bpm": p.bpm, "key": p.key}


@router.patch("/projects/{project_id}/creative")
def creative_patch(
    project_id: int,
    body: CreativePatchIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise _err("PIPE_PROJECT_NOT_FOUND", "工程不存在", 404)
    require_membership(p.workspace_id, user, db, "editor")
    try:
        return studio.patch_creative(
            db,
            project_id=project_id,
            key=body.key,
            bpm=body.bpm,
            groove_id=body.groove_id,
        )
    except ValueError as e:
        code = str(e)
        status = 503 if "UNAVAILABLE" in code else 400
        raise _err(code, code, status) from e


@router.get("/create/grooves")
def list_grooves(user: User = Depends(current_user)):
    _ = user
    return [{"id": k, **v} for k, v in studio.GROOVES.items()]


@router.get("/create/grooves/{groove_id}/pad")
def groove_pad(groove_id: str, user: User = Depends(current_user)):
    _ = user
    path = studio.groove_pad_path(groove_id)
    if not path:
        raise _err("GROOVE_UNAVAILABLE", "未知律动", 404)
    return FileResponse(path, media_type="audio/wav", filename=f"{groove_id}.wav")


@router.post("/workspaces/{workspace_id}/create/drive/snapshot")
def drive_snapshot(
    workspace_id: int,
    body: DriveIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    p = db.get(Project, body.project_id)
    if not p or p.workspace_id != workspace_id:
        raise _err("PIPE_PROJECT_NOT_FOUND", "工程不存在", 404)
    try:
        snap = studio.build_constraint_snapshot(
            db,
            project_id=body.project_id,
            include_form=body.include_form,
            include_harmony=body.include_harmony,
            include_melody=body.include_melody,
            key=body.key,
            bpm=body.bpm,
            groove=body.groove,
        )
    except ValueError as e:
        raise _err(str(e), str(e), 400) from e
    return snap


@router.post("/projects/{project_id}/create/align")
def put_align(
    project_id: int,
    body: AlignIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise _err("PIPE_PROJECT_NOT_FOUND", "工程不存在", 404)
    require_membership(p.workspace_id, user, db, "editor")
    try:
        return studio.save_align(db, project_id=project_id, mappings=body.mappings)
    except ValueError as e:
        raise _err(str(e), str(e), 400) from e


@router.get("/projects/{project_id}/create/align")
def read_align(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise _err("PIPE_PROJECT_NOT_FOUND", "工程不存在", 404)
    require_membership(p.workspace_id, user, db, "viewer")
    return studio.get_align(db, project_id)


@router.post("/workspaces/{workspace_id}/create/arrange")
def arrange(
    workspace_id: int,
    body: ArrangeIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    p = db.get(Project, body.project_id)
    if not p or p.workspace_id != workspace_id:
        raise _err("PIPE_PROJECT_NOT_FOUND", "工程不存在", 404)
    try:
        return studio.run_arrange_layers(
            db,
            project_id=body.project_id,
            layers=body.layers,
            brief=body.brief,
            constraints=body.constraints,
        )
    except ValueError as e:
        raise _err(str(e), str(e), 400) from e


@router.get("/workspaces/{workspace_id}/create/vocal/probe")
def vocal_probe(
    workspace_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    return studio.vocal_probe(db, workspace_id)


@router.post("/workspaces/{workspace_id}/create/vocal")
def vocal_start(
    workspace_id: int,
    body: VocalIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    p = db.get(Project, body.project_id)
    if not p or p.workspace_id != workspace_id:
        raise _err("PIPE_PROJECT_NOT_FOUND", "工程不存在", 404)
    try:
        return studio.start_vocal_job_payload(
            db,
            workspace_id=workspace_id,
            project_id=body.project_id,
            brief=body.brief,
        )
    except ValueError as e:
        code = str(e)
        raise _err(code, "无人声运行时或未配置密钥", 503) from e
