"""Job queue: SQLite claim for API / Worker (CAP-GEN-08)."""

from __future__ import annotations

import os
import socket
from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..models import Job


def worker_id() -> str:
    return os.environ.get("WORKER_ID") or f"{socket.gethostname()}:{os.getpid()}"


def claim_next(db: Session, *, owner: str | None = None) -> Job | None:
    """Atomically claim one queued job → running. Returns Job or None."""
    owner = owner or worker_id()
    # SQLite: pick id then conditional update
    row = (
        db.query(Job.id)
        .filter(Job.status == "queued")
        .order_by(Job.id.asc())
        .limit(1)
        .first()
    )
    if not row:
        return None
    job_id = int(row[0])
    now = datetime.utcnow().isoformat()
    updated = db.execute(
        text(
            "UPDATE jobs SET status='running', progress=20, "
            "claimed_by=:owner, claimed_at=:now "
            "WHERE id=:id AND status='queued'"
        ),
        {"owner": owner, "now": now, "id": job_id},
    )
    db.commit()
    if updated.rowcount != 1:
        return None
    return db.get(Job, job_id)


def reclaim_stale(db: Session, *, older_than_sec: int = 1800) -> int:
    """Re-queue jobs stuck in running without progress (crash recovery)."""
    cutoff = (datetime.utcnow() - timedelta(seconds=older_than_sec)).isoformat()
    result = db.execute(
        text(
            "UPDATE jobs SET status='queued', progress=0, claimed_by='', claimed_at='' "
            "WHERE status='running' AND claimed_at != '' AND claimed_at < :cutoff"
        ),
        {"cutoff": cutoff},
    )
    db.commit()
    return int(result.rowcount or 0)
