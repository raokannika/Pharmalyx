"""
Pharmalyx — Production FastAPI Application.

AI-Powered Pharmaceutical Research Intelligence System.
Main entry point for Uvicorn / ASGI server.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from routes.query import router as query_router
from routes.export import router as export_router
from routes.auth import router as auth_router
from services.session_service import SessionService

# Configure logging
logging.basicConfig(
    level=logging.INFO if settings.DEBUG else logging.WARNING,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("pharmalyx.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle events."""
    logger.info("Initializing Pharmalyx Backend Service...")
    # Initialize SQLite database
    session_service = SessionService()
    await session_service.init_db()
    logger.info("Pharmalyx Backend Service ready on http://%s:%d",
                settings.BACKEND_HOST, settings.BACKEND_PORT)
    yield
    logger.info("Shutting down Pharmalyx Backend Service...")


app = FastAPI(
    title="Pharmalyx API",
    description="AI-Powered Pharmaceutical Research Intelligence System — 6-Agent Pipeline API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Enable CORS for Flutter mobile/web apps
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(auth_router)
app.include_router(query_router)
app.include_router(export_router)


@app.get("/")
async def root():
    return {
        "message": "Pharmalyx AI Pharmaceutical Research Intelligence API",
        "docs": "/docs",
        "health": "/api/v1/health",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=settings.DEBUG,
    )
