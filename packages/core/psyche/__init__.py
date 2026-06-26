"""
Psyche — Multi-Agent Personality Framework

Traits are LangGraph node interceptors that change how an agent reasons,
what tools it calls, and when it refuses to act.
"""

from .traits import Trait, TraitProfile, TraitName, AGENT_IDENTITIES
from .state import PsycheState
from .profile import AgentProfile, VEIL, SPARK, MIRROR, DRIFT, ANCHOR, ALL_AGENTS
from .modifiers import (
    apply_fear_modifier,
    apply_courage_modifier,
    apply_honesty_modifier,
    apply_creativity_modifier,
    apply_confidence_modifier,
    MODIFIER_MAP,
)
from .agent_subgraphs import SHARED_COUNCIL_SYSTEM_PROMPT, run_agent_pipeline
from .council import Council

__all__ = [
    "Trait",
    "TraitProfile",
    "TraitName",
    "AGENT_IDENTITIES",
    "PsycheState",
    "AgentProfile",
    "VEIL",
    "SPARK",
    "MIRROR",
    "DRIFT",
    "ANCHOR",
    "ALL_AGENTS",
    "apply_fear_modifier",
    "apply_courage_modifier",
    "apply_honesty_modifier",
    "apply_creativity_modifier",
    "apply_confidence_modifier",
    "MODIFIER_MAP",
    "SHARED_COUNCIL_SYSTEM_PROMPT",
    "run_agent_pipeline",
    "Council",
]
