"""
Pharmalyx — FastAPI Application Entry Point
Phase 1: Project Scaffolding
"""

from fastapi import FastAPI

app = FastAPI(
    title="Pharmalyx API",
    description="AI-Powered Pharmaceutical Research Intelligence System Backend",
    version="0.1.0",
)


@app.get("/")
def root():
    return {"message": "Pharmalyx API Scaffold"}
