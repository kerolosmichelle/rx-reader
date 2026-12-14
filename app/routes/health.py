"""GET /api/v1/health: حالة كل provider، والقاعدة، ومكتبة الأمثلة."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.core.image import quality_gate

router = APIRouter(tags=["health"])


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
            "version": quality_gate().get("version"),
            "blocking": quality_gate()["blocking"],
            "advisory": quality_gate()["advisory"],
        },
        "auth": {
            "api_keys_configured": state.api_keys.required,
            "read_requires_key": settings.require_api_key_for_read,
            "corrections_require_key": state.api_keys.required,
        },
        "write_path": {
            "exposed": settings.write_path_exposed,
            "bind_host": settings.bind_host,
            "api_keys_configured": state.api_keys.required,
        },
        "rate_limit": state.rate_limiter.status(),
        "corrections": {
            "in_prompt": settings.corrections_in_prompt,
            "max_medicines": settings.corrections_max_medicines,
        },
        "privacy": {
            "store_raw": settings.store_raw,
            "delete_image_after": settings.delete_image_after,
        },
    }
