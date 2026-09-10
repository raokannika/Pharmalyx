"""
Pharmalyx — FastAPI Application Entry Point
"""

from fastapi import FastAPI
from app.api.contradiction import router as contradiction_router
from app.api.evidence import router as evidence_router
from app.api.query import router as query_router
from app.api.ranking import router as ranking_router
from app.api.synthesis import router as synthesis_router

app = FastAPI(
    title="Pharmalyx API",
    description="AI-Powered Pharmaceutical Research Intelligence System Backend",
    version="0.8.0",
)

# Register API routes
app.include_router(query_router)
app.include_router(evidence_router)
app.include_router(ranking_router)
app.include_router(contradiction_router)
app.include_router(synthesis_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
