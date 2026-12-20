from datetime import datetime

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from .db import get_db
from .models import EditLock, Membership, User
from .security import decode_token


def current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未登录")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = decode_token(token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="令牌无效") from exc
    user = db.get(User, int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    return user


def require_membership(
    workspace_id: int,
    user: User,
    db: Session,
    min_role: str = "viewer",
) -> Membership:
    m = (
        db.query(Membership)
        .filter(Membership.workspace_id == workspace_id, Membership.user_id == user.id)
        .first()
    )
    if not m:
        raise HTTPException(status_code=403, detail="无工作区权限")
    rank = {"viewer": 1, "editor": 2, "owner": 3}
    if rank.get(m.role, 0) < rank.get(min_role, 0):
        raise HTTPException(status_code=403, detail="权限不足")
    return m


def require_project_lock(project_id: int, user: User, db: Session) -> None:
    lock = db.get(EditLock, project_id)
    now = datetime.utcnow()
    if lock and lock.expires_at > now and lock.user_id != user.id:
        raise HTTPException(
            status_code=409,
            detail=f"工程由 {lock.user_email or lock.user_id} 编辑中",
        )
