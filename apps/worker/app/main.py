"""XFAiMusicAgent Worker — claim queued jobs from shared SQLite and run them.

Usage (same DB as API):
  cd apps/api
  set JOB_EXECUTOR=worker
  # start API...
  cd ../worker
  set PYTHONPATH=../api
  python -m app.main

Or: apps/api/scripts/start-worker.ps1
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

# Resolve apps/api onto sys.path so `import app.*` works
API_ROOT = Path(__file__).resolve().parents[2] / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.db import SessionLocal, engine  # noqa: E402
from app.migrate import ensure_job_claim_columns  # noqa: E402
from app.models import Base  # noqa: E402
from app.services.job_queue import claim_next, reclaim_stale, worker_id  # noqa: E402
from app.services.job_runner import run_job  # noqa: E402


def main() -> None:
    poll = float(os.environ.get("WORKER_POLL_SEC", "1.0"))
    stale = int(os.environ.get("WORKER_STALE_SEC", "1800"))
    wid = worker_id()
    Base.metadata.create_all(bind=engine)
    ensure_job_claim_columns(engine)
    print(f"XFAiMusicAgent worker ready id={wid} poll={poll}s db={engine.url}")

    ticks = 0
    while True:
        ticks += 1
        db = SessionLocal()
        try:
            if ticks % 30 == 0:
                n = reclaim_stale(db, older_than_sec=stale)
                if n:
                    print(f"[worker] reclaimed {n} stale jobs")
            job = claim_next(db, owner=wid)
        finally:
            db.close()

        if job:
            print(f"[worker] claimed job={job.id} cap={job.capability_id}")
            run_job(job.id, already_running=True)
            print(f"[worker] finished job={job.id}")
        else:
            time.sleep(poll)


if __name__ == "__main__":
    main()
