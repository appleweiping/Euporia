"""Euporia (Εὐπορία): Capability Governance Runtime & Skill Suite for AI Agents."""

from __future__ import annotations

__version__ = "1.0.0"

from .parser import Issue, SkillIR, discover_skills, read_skill, validate_skills
from .router import RouteCandidate, RouteDecision, route_query

__all__ = [
    "__version__",
    "Issue",
    "RouteCandidate",
    "RouteDecision",
    "SkillIR",
    "discover_skills",
    "read_skill",
    "route_query",
    "validate_skills",
]
