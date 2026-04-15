"""
AgentProfile — binds a trait name to a full TraitProfile and exposes
canonical identity metadata (name, symbol, color).

Pre-built canonical profiles: VEIL, SPARK, MIRROR, DRIFT, ANCHOR.
Each maximises its primary trait while setting others to realistic values.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .traits import Trait, TraitProfile, TraitName, AGENT_IDENTITIES


@dataclass
class AgentProfile:
    """
    Full personality configuration for a single Psyche agent.

    Attributes
    ----------
    trait_name
        The agent's *primary* trait — the one it maximises and that drives
        its distinctive decision-making behaviour.
    trait_profile
        Intensities for all five traits. Defaults to balanced 0.5 across the board.
    """

    trait_name: TraitName
    trait_profile: TraitProfile = field(default_factory=TraitProfile)

    # ------------------------------------------------------------------
    # Identity (read-only, sourced from canonical AGENT_IDENTITIES table)
    # ------------------------------------------------------------------

    @property
    def identity(self) -> dict[str, str]:
        return AGENT_IDENTITIES[self.trait_name]

    @property
    def name(self) -> str:
        """Canonical agent name (e.g. 'Veil', 'Spark')."""
        return self.identity["name"]

    @property
    def symbol(self) -> str:
        """Three-letter display symbol (e.g. 'VEI', 'SPA')."""
        return self.identity["symbol"]

    @property
    def color(self) -> str:
        """Hex colour code for UI rendering (e.g. '#e05a5a')."""
        return self.identity["color"]

    # ------------------------------------------------------------------
    # Trait accessors
    # ------------------------------------------------------------------

    @property
    def primary_trait(self) -> Trait:
        """Return a fully-constructed Trait object for this agent's primary trait."""
        return self.trait_profile.get_trait(self.trait_name)

    def get_trait(self, name: TraitName) -> Trait:
        """Return a Trait for any named trait in this profile."""
        return self.trait_profile.get_trait(name)

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "trait_name": self.trait_name,
            "name": self.name,
            "symbol": self.symbol,
            "color": self.color,
            "traits": self.trait_profile.to_dict(),
        }

    def __repr__(self) -> str:
        return (
            f"AgentProfile(name={self.name!r}, trait_name={self.trait_name!r}, "
            f"primary_intensity={self.primary_trait.intensity:.2f})"
        )


# ---------------------------------------------------------------------------
# Canonical pre-built agent profiles
# Each agent maximises its primary trait. Secondary traits reflect realistic
# personality co-variance (e.g. high fear ↔ low confidence/courage).
# ---------------------------------------------------------------------------

VEIL = AgentProfile(
    trait_name="fear",
    trait_profile=TraitProfile(
        fear=0.9,
        courage=0.15,
        honesty=0.65,
        creativity=0.3,
        confidence=0.2,
    ),
)

SPARK = AgentProfile(
    trait_name="courage",
    trait_profile=TraitProfile(
        fear=0.1,
        courage=0.9,
        honesty=0.5,
        creativity=0.6,
        confidence=0.85,
    ),
)

MIRROR = AgentProfile(
    trait_name="honesty",
    trait_profile=TraitProfile(
        fear=0.4,
        courage=0.5,
        honesty=0.95,
        creativity=0.45,
        confidence=0.5,
    ),
)

DRIFT = AgentProfile(
    trait_name="creativity",
    trait_profile=TraitProfile(
        fear=0.2,
        courage=0.7,
        honesty=0.6,
        creativity=0.95,
        confidence=0.7,
    ),
)

ANCHOR = AgentProfile(
    trait_name="confidence",
    trait_profile=TraitProfile(
        fear=0.1,
        courage=0.8,
        honesty=0.5,
        creativity=0.4,
        confidence=0.95,
    ),
)

ALL_AGENTS: list[AgentProfile] = [VEIL, SPARK, MIRROR, DRIFT, ANCHOR]
