"""
CDA — Contradiction Detection Agent Package
"""

from app.agents.cda.agent import ContradictionDetectionAgent, detect_contradictions
from app.agents.cda.service import ContradictionDetectionService

__all__ = [
    "ContradictionDetectionAgent",
    "ContradictionDetectionService",
    "detect_contradictions",
]
