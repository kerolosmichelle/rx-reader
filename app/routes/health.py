"""GET /api/v1/health: حالة كل provider، والقاعدة، ومكتبة الأمثلة."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request

from app.config import BASE_DIR

router = APIRouter(tags=["health"])


def database_path_label(path: Path) -> str:
    """مسار القاعدة للعرض: نسبي لجذر المشروع، أو اسم الملف بس لو برّه.

    `/health` مش محتاج يعلن المسار المطلق على السيرفر (اسم المستخدم، مجلد
    التشغيل، تخطيط الديسك). اللي محتاج يعرف المسار عنده اللوج عند التشغيل.
    """
    try:
        return str(Path(path).resolve().relative_to(BASE_DIR))
    except (ValueError, OSError):
        return Path(path).name


@router.get("/api/v1/health")
async def health(request: Request):
    state = request.app.state
    settings = state.settings
    db = state.db
    store = state.store

    providers = [provider.health() for provider in state.providers]
    examples = store.records()
    return {
        "ok": bool(providers) and any(provider["available"] for provider in providers),
        "mode": "mock" if all(p["name"].startswith("mock") for p in providers) else "live",
        "prompt_version": settings.prompt_version,
        "providers": providers,
        "database": {
            "path": database_path_label(settings.meds_db_path),
            "available": db is not None,
            "products": db.size if db is not None else 0,
            "gaps": db.data_gaps() if db is not None else [],
        },
        "examples": {"count": len(examples)},
        "limits": {
            "consensus_min": settings.consensus_min,
            "max_examples": settings.max_examples,
            "request_timeout_s": settings.request_timeout_s,
            "total_timeout_s": settings.total_timeout_s,
            "image_max_mb": settings.image_max_mb,
            "image_max_side": settings.image_max_side,
        },
        "privacy": {
            "store_raw": settings.store_raw,
            "delete_image_after": settings.delete_image_after,
        },
    }
