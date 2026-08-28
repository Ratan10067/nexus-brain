"""
NexusBrain — Main FastAPI Application Entrypoint.

Initializes async database engines, CORS middleware, API route routers,
and health endpoints.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import agent, capture, google_auth, tasks
from app.config import get_settings
from app.db.database import init_db

# Configure clean structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("nexus_brain")

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application startup and shutdown lifespan management."""
    logger.info("Initializing %s v%s...", settings.app_name, settings.app_version)
    await init_db()
    logger.info("%s ready to serve requests!", settings.app_name)
    yield
    logger.info("Shutting down %s...", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Hybrid Edge-Cloud Autonomous Personal Intelligence Agent",
    lifespan=lifespan,
)

# CORS Middleware for Next.js Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(capture.router)
app.include_router(tasks.router)
app.include_router(agent.router)
app.include_router(google_auth.router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "local_slm": settings.ollama_model,
        "cloud_model": settings.gemini_model,
    }
