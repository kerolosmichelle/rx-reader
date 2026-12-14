"""FastAPI app: باك اند واحد، صفحة واحدة، وقاعدة SQLite (القسم 12).

    uvicorn app.main:app --reload --port 8000

مفيش Docker ولا خدمة تانية. لو مفيش أي مفتاح، النظام بيشتغل بالـ mock providers.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR, load_settings
from app.core.auth import ApiKeys
from app.core.cache import Cache
from app.core.examples import ExampleStore
from app.core.ratelimit import RateLimiter
from app.core.validate import MedicineDB
from app.providers import build_providers
from app.routes import corrections, health, read

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("roshtaty")

WEB_DIR = BASE_DIR / "web"


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()
    app.state.settings = settings

    providers = build_providers(settings)
    app.state.providers = providers
    if not providers:
        logger.warning(
            "مفيش provider جاهز: ضيف مفتاح في .env أو خلي MOCK_MODE=auto. السيرفر شغال برضه."
        )
    elif all(provider.name.startswith("mock") for provider in providers):
        logger.warning(
            "شغال بالـ mock providers (MOCK_MODE=%s, MOCK_VARIANT=%s): مفيش استدعاء API ولا شبكة.",
            settings.mock_mode,
            settings.mock_variant,
        )

    try:
        app.state.db = MedicineDB(settings.meds_db_path)
        logger.info(
            "medicine database: %s products from %s",
            app.state.db.size,
            app.state.db.path,
        )
    except FileNotFoundError as exc:
        app.state.db = None
        logger.error("%s", exc)
        logger.error(
            "التطبيق شغال من غير قاعدة أدوية: الاسم بيتعرض زي ما اتقرا، "
            "ومن غير مرحلة تانية للمرشحين."
        )

    app.state.store = ExampleStore(settings.examples_dir)
    app.state.cache = Cache(settings.cache_dir, enabled=True)
    app.state.api_keys = ApiKeys(settings.api_keys)
    app.state.rate_limiter = RateLimiter(
        settings.rate_limit_per_minute,
        settings.rate_limit_burst,
        settings.rate_limit_enabled,
    )
    if settings.write_path_exposed:
        logger.warning(
            "مسار الكتابة مكشوف: API_KEYS فاضي والسيرفر على %s مش localhost. "
            "/api/v1/corrections مفتوح لأي حد على الشبكة يقدر يكتب تصحيح، "
            "والتصحيح بيتحط في الأمثلة اللي بتوجّه القراءة اللي بعده. "
            "حط مفتاح في .env أو خلّي HOST=127.0.0.1.",
            settings.bind_host,
        )
    elif not app.state.api_keys.required:
        logger.info(
            "API_KEYS فاضي بس السيرفر على %s: مسار الكتابة محلي بس (وضع تطوير).",
            settings.bind_host,
        )
    settings.sessions_dir.mkdir(parents=True, exist_ok=True)

    yield


app = FastAPI(title="Roshtaty v2", version="0.1.0", lifespan=lifespan)

# المسارات اللي بتستهلك providers أو بتكتب في المكتبة
GUARDED_PATHS = {"/api/v1/read", "/api/v1/corrections"}


def _client_key(request) -> str:
    client = request.client
    return (client.host if client else "") or "unknown"


@app.middleware("http")
async def limit_requests(request, call_next):
    """حد المعدل لكل عميل على المسارات الغالية، قبل أي قراءة للجسم."""
    if request.url.path in GUARDED_PATHS:
        limiter = getattr(request.app.state, "rate_limiter", None)
        if limiter is not None:
            allowed, retry_after, _remaining = limiter.check(_client_key(request))
            if not allowed:
                wait = max(1, int(retry_after + 0.999))
                return JSONResponse(
                    status_code=429,
                    headers={"Retry-After": str(wait)},
                    content={
                        "detail": {
                            "code": "rate_limited",
                            "message": (
                                f"طلبات كتير من الجهاز ده. استنى {wait} ثانية وجرّب تاني."
                            ),
                            "retry_after_s": wait,
                        }
                    },
                )
    return await call_next(request)

app.include_router(read.router)
app.include_router(corrections.router)
app.include_router(health.router)

if WEB_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(Path(WEB_DIR) / "index.html")
