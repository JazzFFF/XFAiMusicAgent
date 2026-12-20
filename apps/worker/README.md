# Worker

Queue consumer for XFAiMusicAgent Jobs (Wave3).

## Mode

- Shared SQLite with API (`apps/api/data/xfmusic.db`)
- Atomic claim: `queued` → `running` + `claimed_by`
- Execution: `app.services.job_runner.run_job` (same as API)

## Run

```powershell
# Terminal A — API must enqueue only
cd apps/api
$env:JOB_EXECUTOR = "worker"
python -m uvicorn app.main:app --host 127.0.0.1 --port 18082

# Terminal B — worker
cd apps/api
.\scripts\start-worker.ps1
```

Env:

| Var | Default | Meaning |
|-----|---------|---------|
| `JOB_EXECUTOR` | `api` | API: `worker` = enqueue only |
| `WORKER_POLL_SEC` | `1` | Idle sleep |
| `WORKER_STALE_SEC` | `1800` | Re-queue stuck running |
| `WORKER_ID` | host:pid | Claim owner label |
