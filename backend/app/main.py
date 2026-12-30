from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from . import models  # noqa: F401  (register SQLAlchemy models)
from .config.db import Base, SessionLocal, engine
from .config.env import settings
from .jobs.overdue_checker import start_scheduler, stop_scheduler
from .routes import admin, apply, assets, auth, me, payments, scoring
from .utils import kigali_now


@asynccontextmanager
async def lifespan(_: FastAPI):
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
    if settings.seed_demo_data:
        from .seed import seed_if_empty

        seed_if_empty()
    if settings.enable_scheduler:
        start_scheduler()
    yield
    if settings.enable_scheduler:
        stop_scheduler()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Hire-purchase API for productive assets in Rwanda. Next.js frontend, Python backend, PostgreSQL.",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["system"])
def health() -> dict:
    database = "ok"
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover - only hit when the database is down
        database = f"error: {type(exc).__name__}"
    return {
        "status": "ok" if database == "ok" else "degraded",
        "service": settings.app_name,
        "environment": settings.environment,
        "database": database,
        "payment_provider": settings.payment_provider,
        "lockout_provider": settings.lockout_provider,
        "time": kigali_now().isoformat(),
    }


@app.get("/api", tags=["system"])
def api_root() -> dict:
    return {"service": settings.app_name, "version": "0.1.0", "docs": "/api/docs"}


for router in (auth.router, assets.router, scoring.router, apply.router, payments.router, me.router, admin.router):
    app.include_router(router, prefix="/api")

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
