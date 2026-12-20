"""XFAiMusicAgent API — BFF entry."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import Base, SessionLocal, engine
from .env_loader import load_api_env
from .migrate import ensure_job_claim_columns, ensure_listen_theme_column, ensure_track_lyrics_project_id
from .routers import ai, assets, content, convert, core, create, library, partner, playlists, system
from .seed import sanitize_runtime_health, seed_if_empty

# Local secrets: apps/api/.env (MUREKA_API_KEY, …) — never commit
load_api_env()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_job_claim_columns(engine)
    ensure_track_lyrics_project_id(engine)
    ensure_listen_theme_column(engine)
    db = SessionLocal()
    try:
        seed_if_empty(db)
        sanitize_runtime_health(db)
    finally:
        db.close()
    yield


app = FastAPI(title="XFAiMusicAgent API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3082",
        "http://127.0.0.1:3082",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(core.router)
app.include_router(ai.router)
app.include_router(assets.router)
app.include_router(content.router)
app.include_router(library.router)
app.include_router(playlists.router)
app.include_router(partner.router)
app.include_router(system.router)
app.include_router(convert.router)
app.include_router(create.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "api"}
