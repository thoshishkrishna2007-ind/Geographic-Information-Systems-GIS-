"""GeoShield FastAPI Application Entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router as api_router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.services.seed_service import seed_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("geoshield")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize schema and seed regional Krishna-Godavari demo dataset if empty."""
    logger.info("Initializing GeoShield database schema...")
    init_db()
    with SessionLocal() as db:
        counts = seed_database(db, force=False)
        if any(counts.values()):
            logger.info("Seeded initial demonstration records: %s", counts)
    yield
    logger.info("GeoShield backend shutting down cleanly.")


settings = get_settings()

app = FastAPI(
    title="GeoShield — Geospatial Disaster Intelligence & Emergency Response API",
    version=settings.app_version,
    description=(
        "Full-stack GIS Disaster Intelligence & Emergency Response backend developed as an "
        "academic B.Tech CSE project by V. Thoshish Krishna (258P1A05G4), "
        "Aditya College of Engineering, Madanapalle."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Check backend logs for diagnostics."},
    )


@app.get("/", tags=["System"])
def root() -> dict[str, str]:
    return {
        "application": "GeoShield — Geospatial Disaster Intelligence & Emergency Response Platform",
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/api/v1/health",
    }


app.include_router(api_router)
