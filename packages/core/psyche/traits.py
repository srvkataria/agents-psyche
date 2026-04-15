"""
Trait definitions and intensity scale for the Psyche framework.

A trait is a named intensity value [0.0, 1.0] that intercepts the agent graph
at specific decision points. It is NOT a system prompt modifier.

Intensity thresholds:
  low    < 0.4   — dormant / passthrough
  medium 0.4–0.7 — active but permissive
  high   > 0.7   — fully engaged, may block or reroute
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

# ---------------------------------------------------------------------------
# Type alias for valid trait names — never change without updating ALL refs
# ---------------------------------------------------------------------------
TraitName = Literal["fear", "courage", "honesty", "creativity", "confidence"]

TRAIT_NAMES: tuple[TraitName, ...] = (
    "fear",
    "courage",
    "honesty",
    "creativity",
    "confidence",
)

# ---------------------------------------------------------------------------
# Canonical agent identities — names and colors are normative, do not change
# without updating AGENTS.md, playground/src/agents/config.ts, and docs/
# ---------------------------------------------------------------------------
AGENT_IDENTITIES: dict[str, dict[str, str]] = {
    "fear":       {"name": "Veil",   "symbol": "VEI", "color": "#e05a5a"},
    "courage":    {"name": "Spark",  "symbol": "SPA", "color": "#f4a23a"},
    "honesty":    {"name": "Mirror", "symbol": "MIR", "color": "#4fc3a1"},
    "creativity": {"name": "Drift",  "symbol": "DRI", "color": "#b06ef3"},
    "confidence": {"name": "Anchor", "symbol": "ANC", "color": "#5ba8f5"},
    "synthesis":  {"name": "Prism",  "symbol": "PRI", "color": "#f0e060"},
}

# Which node types each trait intercepts
TRAIT_TRIGGERS: dict[TraitName, list[str]] = {
    "fear":       ["tool"],
    "courage":    ["uncertainty"],
    "honesty":    ["response"],
    "creativity": ["planning"],
    "confidence": ["output"],
}


# ---------------------------------------------------------------------------
# Trait dataclass
# ---------------------------------------------------------------------------

@dataclass
class Trait:
    """
    A single trait with an intensity value and the node types it intercepts.

    Attributes:
        name:      One of the five canonical trait names.
        intensity: Float in [0.0, 1.0]. 0.0 = dormant, 1.0 = fully active.
        triggers:  List of node-type strings this trait watches.
    """

    name: TraitName
    intensity: float
    triggers: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not 0.0 <= self.intensity <= 1.0:
            raise ValueError(
                f"Trait intensity must be in [0.0, 1.0], got {self.intensity!r}"
            )

    @property
    def level(self) -> Literal["low", "medium", "high"]:
        """Human-readable intensity level for logging and display."""
        if self.intensity < 0.4:
            return "low"
        elif self.intensity <= 0.7:
            return "medium"
        return "high"

    def __repr__(self) -> str:
        return f"Trait(name={self.name!r}, intensity={self.intensity:.2f}, level={self.level!r})"


# ---------------------------------------------------------------------------
# TraitProfile — holds intensity for all five traits simultaneously
# ---------------------------------------------------------------------------

@dataclass
class TraitProfile:
    """
    A complete personality profile: one intensity value per trait.

    Used by AgentProfile to describe an agent's full psychological makeup.
    """

    fear: float = 0.5
    courage: float = 0.5
    honesty: float = 0.5
    creativity: float = 0.5
    confidence: float = 0.5

    def __post_init__(self) -> None:
        for name in TRAIT_NAMES:
            v = getattr(self, name)
            if not 0.0 <= v <= 1.0:
                raise ValueError(
                    f"TraitProfile.{name} must be in [0.0, 1.0], got {v!r}"
                )

    def to_dict(self) -> dict[str, float]:
        """Serialise to a plain dict for state storage."""
        return {name: getattr(self, name) for name in TRAIT_NAMES}

    def get_trait(self, name: TraitName) -> Trait:
        """Return a fully-constructed Trait object for the given name."""
        return Trait(
            name=name,
            intensity=getattr(self, name),
            triggers=TRAIT_TRIGGERS[name],
        )

    @classmethod
    def from_dict(cls, d: dict[str, float]) -> "TraitProfile":
        """Reconstruct a TraitProfile from a serialised dict."""
        return cls(**{k: v for k, v in d.items() if k in TRAIT_NAMES})
