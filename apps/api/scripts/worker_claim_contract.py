#!/usr/bin/env python3
"""Worker claim contract: enqueue with JOB_EXECUTOR=worker → claim → run_job → succeeded."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

API_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_ROOT))

# Force migrate columns
from app.db import SessionLocal, engine  # noqa: E402
from app.migrate import ensure_job_claim_columns  # noqa: E402
from app.models import Base, Job  # noqa: E402
from app.services.job_queue import claim_next, worker_id  # noqa: E402
from app.services.job_runner import run_job  # noqa: E402

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("PASS" if ok else "FAIL"), name, detail)


def main() -> int:
    Base.metadata.create_all(bind=engine)
    ensure_job_claim_columns(engine)

    db = SessionLocal()
    try:
        # clean leftover test jobs optional — insert one lexicon job (no provider needed)
        job = Job(
            project_id=None,
            capability_id="lexicon.expand",
            runtime="local",
            model_id="local",
            status="queued",
            progress=0,
            input_json=json.dumps({"seed": "光"}, ensure_ascii=False),
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        jid = job.id
        check("enqueue queued", job.status == "queued", f"id={jid}")
    finally:
        db.close()

    db = SessionLocal()
    try:
        claimed = claim_next(db, owner="test-worker")
        check("claim_next", claimed is not None and claimed.id == jid, str(claimed and claimed.id))
        check(
            "claimed fields",
            bool(claimed and claimed.status == "running" and claimed.claimed_by == "test-worker"),
            f"by={claimed and claimed.claimed_by}",
        )
        # second claim should not get same job
        other = claim_next(db, owner="test-worker-2")
        check(
            "no double claim same",
            other is None or other.id != jid,
            f"other={other and other.id}",
        )
    finally:
        db.close()

    run_job(jid, already_running=True)

    db = SessionLocal()
    try:
        job = db.get(Job, jid)
        check(
            "run_job succeeded",
            bool(job and job.status == "succeeded"),
            f"status={job and job.status} err={job and job.error_code}",
        )
        body = json.loads(job.result_json or "{}") if job else {}
        check("lexicon terms present", bool(body.get("terms") or body.get("ok")), str(body)[:120])
    finally:
        db.close()

    check("worker_id non-empty", bool(worker_id()), worker_id())

    failed = [r for r in results if not r[1]]
    print("---")
    print(f"Total {len(results)} PASS {len(results) - len(failed)} FAIL {len(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
