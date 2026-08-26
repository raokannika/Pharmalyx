# Pharmalyx Backend Service

FastAPI backend for the Pharmalyx AI-Powered Pharmaceutical Research Intelligence System.

## Directory Structure

```text
backend/
├── app/
│   ├── agents/
│   │   ├── qua/     # QUA — Query Understanding Agent
│   │   ├── ra/      # RA — Retrieval Agent
│   │   ├── era/     # ERA — Evidence Ranking Agent
│   │   ├── cda/     # CDA — Contradiction Detection Agent
│   │   ├── sa/      # SA — Summarisation Agent
│   │   └── rga/     # RGA — Response Generation Agent
│   ├── api/         # API routes
│   ├── core/        # Core configuration & settings
│   ├── models/      # Data models & schemas
│   ├── services/    # Business services
│   └── main.py      # FastAPI entry point
├── tests/           # Backend unit and integration tests
├── requirements.txt # Python dependencies
└── README.md
```

## Current Status

**Phase 1: Project Scaffolding**. FastAPI app entry point and module structures are established. Agent pipelines and API endpoints will be implemented in subsequent phases.
