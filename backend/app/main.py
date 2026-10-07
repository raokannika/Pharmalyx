"""
Pharmalyx — FastAPI Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from app.api.consolidated import router as consolidated_router
from app.api.contradiction import router as contradiction_router
from app.api.evidence import router as evidence_router
from app.api.query import router as query_router
from app.api.ranking import router as ranking_router
from app.api.response import router as response_router
from app.api.synthesis import router as synthesis_router

app = FastAPI(
    title="Pharmalyx API",
    description="AI-Powered Pharmaceutical Research Intelligence System Backend",
    version="1.0.0",
)

# Enable CORS for Flutter web / mobile app requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(consolidated_router)
app.include_router(query_router)
app.include_router(evidence_router)
app.include_router(ranking_router)
app.include_router(contradiction_router)
app.include_router(synthesis_router)
app.include_router(response_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
