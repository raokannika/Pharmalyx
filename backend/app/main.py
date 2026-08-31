"""
Pharmalyx — FastAPI Application Entry Point
"""

from fastapi import FastAPI
from app.api.query import router as query_router

app = FastAPI(
    title="Pharmalyx API",
    description="AI-Powered Pharmaceutical Research Intelligence System Backend",
    version="0.4.0",
)

# Register API routes
app.include_router(query_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
