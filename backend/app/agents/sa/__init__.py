"""
SA — Summarisation Agent Package
"""

from app.agents.sa.agent import SummarisationAgent, synthesize_research
from app.agents.sa.service import SummarisationService

__all__ = [
    "SummarisationAgent",
    "SummarisationService",
    "synthesize_research",
]
