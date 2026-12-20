from sqlalchemy.orm import Session

from .models import LexiconEntry, Membership, RuntimeConfig, User, Workspace
from .security import hash_password
import json


def _runtime_configured(cfg: dict) -> bool:
    if cfg.get("endpoint") or cfg.get("base_url") or cfg.get("musicgen_base_url"):
        return True
    provider = str(cfg.get("music_provider") or "").lower()
    if provider == "mureka" and (cfg.get("api_key") or cfg.get("mureka_api_key")):
        return True
    if provider in ("musicgen", "musicgen_local", "local_musicgen"):
        return True
    return False


def sanitize_runtime_health(db: Session) -> None:
    """Clear fake-green: unconfigured runtime must not stay healthy."""
    dirty = False
    for row in db.query(RuntimeConfig).all():
        cfg = json.loads(row.config_json or "{}")
        if not _runtime_configured(cfg):
            if row.healthy or row.last_latency_ms:
                row.healthy = False
                row.last_latency_ms = 0
                dirty = True
    if dirty:
        db.commit()


def seed_if_empty(db: Session) -> None:
    if db.query(User).first():
        return
    owner = User(
        email="demo@example.com",
        password_hash=hash_password("demo1234"),
        display_name="陈制作",
    )
    viewer = User(
        email="viewer@example.com",
        password_hash=hash_password("demo1234"),
        display_name="客户-A",
    )
    db.add_all([owner, viewer])
    db.flush()
    ws = Workspace(name="星火工作室")
    db.add(ws)
    db.flush()
    db.add_all(
        [
            Membership(workspace_id=ws.id, user_id=owner.id, role="owner"),
            Membership(workspace_id=ws.id, user_id=viewer.id, role="viewer"),
        ]
    )
    for runtime in ("cloud", "local", "nvidia.nim", "nvidia.local"):
        db.add(
            RuntimeConfig(
                workspace_id=ws.id,
                runtime=runtime,
                config_json="{}",
                healthy=False,
                last_latency_ms=0,
            )
        )
    db.add_all(
        [
            LexiconEntry(
                workspace_id=ws.id, kind="rhyme", term="光", body="光芒,天亮,城墙,方向,声响"
            ),
            LexiconEntry(
                workspace_id=ws.id, kind="imagery", term="夜城", body="霓虹,玻璃雨,孤行"
            ),
            LexiconEntry(
                workspace_id=ws.id, kind="genre", term="暗波电子", body="synth bass, sidechain, cold pad"
            ),
            LexiconEntry(
                workspace_id=ws.id,
                kind="prompt",
                term="星火暗波厂牌腔",
                body="禁忌:血腥详细描写;竞品曲名",
            ),
        ]
    )
    db.commit()
