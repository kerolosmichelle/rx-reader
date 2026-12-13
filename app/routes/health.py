"""GET /api/v1/health: حالة كل provider، والقاعدة، ومكتبة الأمثلة."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.core.image import quality_gate, quality_gate_status

router = APIRouter(tags=["health"])


@router.get("/api/v1/health")
async def health(request: Request):
    state = request.app.state
    settings = state.settings
    db = state.db
    store = state.store

    gate = quality_gate()
    providers = [provider.health() for provider in state.providers]
    examples = store.records()
    return {
        "ok": bool(providers) and any(provider["available"] for provider in providers),
        "mode": "mock" if all(p["name"].startswith("mock") for p in providers) else "live",
        "prompt_version": settings.prompt_version,
        "providers": providers,
        "database": {
            "path": str(settings.meds_db_path),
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
        "quality_gate": {
            # source=defaults معناه الملف مش محمّل: الخدمة شغالة بحدود افتراضية
            **quality_gate_status(),
            "version": gate.get("version"),
            "blocking": gate["blocking"],
            "advisory": gate["advisory"],
        },
        "privacy": {
            "store_raw": settings.store_raw,
            "delete_image_after": settings.delete_image_after,
        },
    }
