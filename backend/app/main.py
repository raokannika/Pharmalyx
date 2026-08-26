"""
Pharmalyx — FastAPI Application Entry Point
Phase 1: Project Scaffolding
"""

from fastapi import FastAPI

app = FastAPI(title="Pharmalyx API")


@app.get("/health")
def health_check():
    return {"status": "ok"}
