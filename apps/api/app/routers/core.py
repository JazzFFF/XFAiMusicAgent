from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import current_user, require_membership, require_project_lock
from ..models import EditLock, Membership, Project, User, Variant, Workspace
from ..security import create_token, verify_password

router = APIRouter(tags=["core"])


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class MemberIn(BaseModel):
    email: EmailStr
    role: str = Field(pattern="^(owner|editor|viewer)$")


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    bpm: int = 120
    key: str = "Am"
    style: str = ""


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="邮箱或密码错误")
    token = create_token(user.id, user.email)
    memberships = db.query(Membership).filter(Membership.user_id == user.id).all()
    workspaces = []
    for m in memberships:
        ws = db.get(Workspace, m.workspace_id)
        if ws:
            workspaces.append({"id": ws.id, "name": ws.name, "role": m.role})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "display_name": user.display_name},
        "workspaces": workspaces,
    }


@router.get("/workspaces")
def list_workspaces(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Membership).filter(Membership.user_id == user.id).all()
    out = []
    for m in rows:
        ws = db.get(Workspace, m.workspace_id)
        if ws:
            out.append({"id": ws.id, "name": ws.name, "role": m.role})
    return out


@router.get("/workspaces/{workspace_id}/members")
def list_members(
    workspace_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    rows = db.query(Membership).filter(Membership.workspace_id == workspace_id).all()
    result = []
    for i, m in enumerate(rows, start=1):
        u = db.get(User, m.user_id)
        result.append(
            {
                "index": i,
                "user_id": m.user_id,
                "email": u.email if u else "",
                "display_name": u.display_name if u else "",
                "role": m.role,
            }
        )
    return result


@router.post("/workspaces/{workspace_id}/members")
def invite_member(
    workspace_id: int,
    body: MemberIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "owner")
    target = db.query(User).filter(User.email == body.email).first()
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在，请先注册/种子账号")
    exists = (
        db.query(Membership)
        .filter(Membership.workspace_id == workspace_id, Membership.user_id == target.id)
        .first()
    )
    if exists:
        exists.role = body.role
    else:
        db.add(Membership(workspace_id=workspace_id, user_id=target.id, role=body.role))
    db.commit()
    return {"ok": True}


@router.get("/workspaces/{workspace_id}/projects")
def list_projects(
    workspace_id: int,
    q: str = "",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "viewer")
    query = db.query(Project).filter(Project.workspace_id == workspace_id)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(Project.name.like(like) | Project.style.like(like))
    rows = query.order_by(Project.updated_at.desc()).all()
    out = []
    for i, p in enumerate(rows, start=1):
        vcount = db.query(Variant).filter(Variant.project_id == p.id).count()
        out.append(
            {
                "index": i,
                "id": p.id,
                "name": p.name,
                "bpm": p.bpm,
                "key": p.key,
                "style": p.style,
                "variant_count": vcount,
                "updated_at": p.updated_at.isoformat() if p.updated_at else "",
                "revision": p.revision,
            }
        )
    return out


@router.post("/workspaces/{workspace_id}/projects")
def create_project(
    workspace_id: int,
    body: ProjectIn,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    require_membership(workspace_id, user, db, "editor")
    if not body.name.strip():
        raise HTTPException(status_code=400, detail="名称不能为空")
    p = Project(
        workspace_id=workspace_id,
        name=body.name.strip(),
        bpm=body.bpm,
        key=body.key,
        style=body.style,
    )
    db.add(p)
    db.flush()
    v = Variant(project_id=p.id, name="v1 初稿", snapshot_json="{}")
    db.add(v)
    db.flush()
    p.current_variant_id = v.id
    db.commit()
    db.refresh(p)
    return {"id": p.id, "name": p.name}


@router.get("/projects/{project_id}")
def get_project(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    return {
        "id": p.id,
        "workspace_id": p.workspace_id,
        "name": p.name,
        "bpm": p.bpm,
        "key": p.key,
        "style": p.style,
        "current_variant_id": p.current_variant_id,
        "revision": p.revision,
    }


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "owner")
    db.query(Variant).filter(Variant.project_id == p.id).delete()
    db.delete(p)
    db.commit()
    return {"ok": True}


@router.post("/projects/{project_id}/lock")
def acquire_lock(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    m = require_membership(p.workspace_id, user, db, "editor")
    if m.role == "viewer":
        raise HTTPException(status_code=403, detail="权限不足")
    now = datetime.utcnow()
    lock = db.get(EditLock, project_id)
    if lock and lock.expires_at > now and lock.user_id != user.id:
        raise HTTPException(
            status_code=409,
            detail=f"工程由 {lock.user_email} 编辑中",
        )
    expires = now + timedelta(minutes=20)
    if lock:
        lock.user_id = user.id
        lock.user_email = user.email
        lock.expires_at = expires
    else:
        db.add(
            EditLock(
                project_id=project_id,
                user_id=user.id,
                user_email=user.email,
                expires_at=expires,
            )
        )
    db.commit()
    return {"holder": user.email, "expires_at": expires.isoformat(), "readonly": False}


@router.get("/projects/{project_id}/lock")
def get_lock(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Project, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="工程不存在")
    require_membership(p.workspace_id, user, db, "viewer")
    lock = db.get(EditLock, project_id)
    now = datetime.utcnow()
    if not lock or lock.expires_at <= now:
        return {"locked": False, "readonly": False}
    return {
        "locked": True,
        "holder": lock.user_email,
        "expires_at": lock.expires_at.isoformat(),
        "readonly": lock.user_id != user.id,
    }


@router.delete("/projects/{project_id}/lock")
def release_lock(
    project_id: int,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    lock = db.get(EditLock, project_id)
    if lock and lock.user_id == user.id:
        db.delete(lock)
        db.commit()
    return {"ok": True}


# silence unused import warning for require_project_lock re-export use in other routers
_ = require_project_lock
