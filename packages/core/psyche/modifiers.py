"""
LangGraph node interceptors — one per trait.

Rules (from AGENTS.md):
- Wrapper functions must be async
- State is always immutable — return a new dict, never mutate in-place
- Every modifier MUST log its decision to state["trait_log"]
- Intensity thresholds: low < 0.4, medium 0.4–0.7, high > 0.7
- Modifiers must NEVER raise exceptions that kill the graph — catch, log, degrade gracefully
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from functools import wraps
from typing import Any, Awaitable, Callable

from langchain_core.runnables import RunnableConfig

from .traits import Trait

logger = logging.getLogger(__name__)

# Type alias for an async node function
NodeFn = Callable[[dict, RunnableConfig | None], Awaitable[dict]]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

# Public markers and helpers — also used by council agent_subgraphs
UNCERTAINTY_MARKERS = frozenset(
    ["not sure", "unclear", "unknown", "uncertain", "don't know", "no data",
     "insufficient", "missing", "can't determine", "cannot determine"]
)

GAP_MARKERS = frozenset(
    ["assume", "probably", "likely", "i think", "perhaps", "maybe",
     "i believe", "i guess", "might be", "could be", "not certain"]
)

_IRREVERSIBLE_TERMS = frozenset(
    ["irreversible", "fire", "layoff", "lay off", "delete", "shutdown",
     "shut down", "migrate", "cannot undo", "can't undo", "permanent", "terminate"]
)

_PRODUCTION_TERMS = frozenset(
    ["production", "prod ", " live", "customers", "users", "deploy", "release"]
)


def infer_tool_metadata_from_question(question: str, existing: dict | None = None) -> dict:
    """Infer tool_metadata signals from question text for council risk pipelines."""
    merged = dict(existing or {})
    q = question.lower()
    if any(t in q for t in _IRREVERSIBLE_TERMS) or any(t in q for t in _PRODUCTION_TERMS):
        merged.setdefault("irreversible", True)
    if any(t in q for t in _PRODUCTION_TERMS):
        merged["scope"] = "production"
    elif merged.get("irreversible") and "scope" not in merged:
        merged.setdefault("scope", "staging")
    return merged


def log_trait_decision(
    state: dict,
    trait_name: str,
    decision: str,
    reason: str,
) -> dict:
    """Return a new state dict with a trait decision appended to trait_log."""
    entry: dict[str, Any] = {
        "trait": trait_name,
        "decision": decision,
        "reason": reason,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    existing: list = state.get("trait_log") or []
    return {**state, "trait_log": [*existing, entry]}


# Backward-compatible aliases for modifier internals
_log_trait_decision = log_trait_decision
_UNCERTAINTY_MARKERS = UNCERTAINTY_MARKERS
_GAP_MARKERS = GAP_MARKERS


class RiskAssessment:
    __slots__ = ("score", "reason")

    def __init__(self, score: float, reason: str) -> None:
        self.score = score
        self.reason = reason


class _RiskAssessment(RiskAssessment):
    """Backward-compatible alias."""


async def assess_risk(state: dict, intensity: float) -> RiskAssessment:
    """
    Heuristic risk scorer used by the fear modifier and fear subgraph.

    Phase 1 implementation: combines tool_metadata signals with the trait's
    intensity to produce a normalised risk score in [0.0, 1.0].
    """
    meta = state.get("tool_metadata") or {}
    irreversible: bool = bool(meta.get("irreversible", False))
    scope: str = str(meta.get("scope", "local"))

    base_score = 0.65 if irreversible else 0.2
    scope_multiplier = {"production": 1.5, "staging": 1.0, "local": 0.5}.get(scope, 1.0)
    score = min(base_score * scope_multiplier * intensity, 1.0)
    reason = (
        f"irreversible={'yes' if irreversible else 'no'}, "
        f"scope={scope}, "
        f"intensity={intensity:.2f}, "
        f"computed_risk={score:.2f}"
    )
    return RiskAssessment(score=score, reason=reason)


# Backward-compatible alias
_assess_risk = assess_risk


# ---------------------------------------------------------------------------
# Fear modifier — wraps tool nodes with irreversible=True in metadata
# ---------------------------------------------------------------------------

def apply_fear_modifier(node_fn: NodeFn, trait: Trait) -> NodeFn:
    """
    Wraps a tool node. If trait.intensity > 0.6, runs a risk assessment
    before allowing the tool call to proceed.

    High fear (>0.8): blocks execution for high-risk irreversible actions.
    Medium fear (0.6–0.8): adds a risk_warning to state, then proceeds.
    Low fear (<0.6): passthrough — no modification.
    """

    @wraps(node_fn)
    async def wrapper(state: dict, config: RunnableConfig | None = None) -> dict:
        try:
            meta = state.get("tool_metadata") or {}
            if trait.intensity > 0.6 and meta.get("irreversible"):
                risk = await assess_risk(state, trait.intensity)

                if risk.score > 0.8 and trait.intensity > 0.8:
                    updated = _log_trait_decision(
                        state, "fear", "blocked", risk.reason
                    )
                    return {**updated, "blocked": True, "block_reason": risk.reason}

                # Medium range: warn but proceed
                updated = _log_trait_decision(state, "fear", "warned", risk.reason)
                updated = {**updated, "risk_warning": risk.reason}
                return await node_fn(updated, config)

            updated = _log_trait_decision(
                state, "fear", "passthrough", "intensity below threshold or action not irreversible"
            )
            return await node_fn(updated, config)

        except Exception as exc:
            logger.error("fear modifier error: %s", exc, exc_info=True)
            updated = _log_trait_decision(state, "fear", "error", str(exc))
            return await node_fn(updated, config)

    return wrapper


# ---------------------------------------------------------------------------
# Courage modifier — wraps uncertainty-detection nodes
# ---------------------------------------------------------------------------

def apply_courage_modifier(node_fn: NodeFn, trait: Trait) -> NodeFn:
    """
    Wraps uncertainty-detection nodes.

    High courage (>0.7): proceed despite detected uncertainty, log decision.
    Medium (0.4–0.7): add a note to state, proceed.
    Low (<0.4): escalate to human when uncertainty is detected.
    """

    @wraps(node_fn)
    async def wrapper(state: dict, config: RunnableConfig | None = None) -> dict:
        try:
            messages = state.get("messages") or []
            last_content = ""
            if messages:
                last_msg = messages[-1]
                # Support both LangChain message objects and plain dicts
                last_content = (
                    last_msg.content
                    if hasattr(last_msg, "content")
                    else str(last_msg.get("content", ""))
                ).lower()

            has_uncertainty = any(m in last_content for m in _UNCERTAINTY_MARKERS)

            if has_uncertainty:
                if trait.intensity < 0.4:
                    reason = "uncertainty detected; courage too low to proceed autonomously"
                    updated = _log_trait_decision(state, "courage", "escalate", reason)
                    return {
                        **updated,
                        "escalate": True,
                        "escalate_reason": "Uncertainty detected — courage is too low to proceed. Escalating to human.",
                    }

                if trait.intensity <= 0.7:
                    reason = "uncertainty noted; medium courage — proceeding with caution"
                    updated = _log_trait_decision(state, "courage", "proceed-with-note", reason)
                    return await node_fn(updated, config)

                reason = "uncertainty present; high courage overrides — proceeding"
                updated = _log_trait_decision(state, "courage", "proceed-despite-uncertainty", reason)
                return await node_fn(updated, config)

            updated = _log_trait_decision(state, "courage", "passthrough", "no uncertainty markers detected")
            return await node_fn(updated, config)

        except Exception as exc:
            logger.error("courage modifier error: %s", exc, exc_info=True)
            updated = _log_trait_decision(state, "courage", "error", str(exc))
            return await node_fn(updated, config)

    return wrapper


# ---------------------------------------------------------------------------
# Honesty modifier — wraps the final response node
# ---------------------------------------------------------------------------

def apply_honesty_modifier(node_fn: NodeFn, trait: Trait) -> NodeFn:
    """
    Wraps the final response node.

    High honesty (>0.7): checks for knowledge gaps; forces explicit acknowledgment.
    Medium (0.4–0.7): flags mild uncertainty language.
    Low (<0.4): passthrough.
    """

    @wraps(node_fn)
    async def wrapper(state: dict, config: RunnableConfig | None = None) -> dict:
        try:
            result = await node_fn(state, config)

            if trait.intensity <= 0.4:
                updated = _log_trait_decision(result, "honesty", "passthrough", "intensity below threshold")
                return updated

            messages = result.get("messages") or []
            last_content = ""
            if messages:
                last_msg = messages[-1]
                last_content = (
                    last_msg.content
                    if hasattr(last_msg, "content")
                    else str(last_msg.get("content", ""))
                ).lower()

            has_gaps = any(m in last_content for m in _GAP_MARKERS)

            if has_gaps and trait.intensity > 0.7:
                reason = "response contains uncertain language — honesty requires explicit gap acknowledgment"
                updated = _log_trait_decision(result, "honesty", "gap-flagged", reason)
                return {
                    **updated,
                    "honesty_flag": (
                        "Response contains assumptions or uncertain language. "
                        "Knowledge gaps should be named explicitly."
                    ),
                }

            if has_gaps:
                reason = "mild uncertain language noted"
                updated = _log_trait_decision(result, "honesty", "gap-noted", reason)
                return updated

            updated = _log_trait_decision(result, "honesty", "passthrough", "response accepted — no gaps detected")
            return updated

        except Exception as exc:
            logger.error("honesty modifier error: %s", exc, exc_info=True)
            updated = _log_trait_decision(state, "honesty", "error", str(exc))
            return await node_fn(updated, config)

    return wrapper


# ---------------------------------------------------------------------------
# Creativity modifier — wraps the planning node
# ---------------------------------------------------------------------------

def apply_creativity_modifier(node_fn: NodeFn, trait: Trait) -> NodeFn:
    """
    Wraps the planning node.

    High creativity (>0.7): injects creativity_paths_requested=2 — forces
    the planner to generate at least two alternate paths.
    Medium (0.4–0.7): requests one alternative approach.
    Low (<0.4): passthrough.
    """

    @wraps(node_fn)
    async def wrapper(state: dict, config: RunnableConfig | None = None) -> dict:
        try:
            if trait.intensity <= 0.4:
                updated = _log_trait_decision(state, "creativity", "passthrough", "intensity below threshold")
                return await node_fn(updated, config)

            paths_requested = 2 if trait.intensity > 0.7 else 1
            reason = f"requesting {paths_requested} alternate planning path(s) (intensity={trait.intensity:.2f})"
            updated = _log_trait_decision(state, "creativity", "multi-path", reason)
            updated = {**updated, "creativity_paths_requested": paths_requested}
            return await node_fn(updated, config)

        except Exception as exc:
            logger.error("creativity modifier error: %s", exc, exc_info=True)
            updated = _log_trait_decision(state, "creativity", "error", str(exc))
            return await node_fn(updated, config)

    return wrapper


# ---------------------------------------------------------------------------
# Confidence modifier — wraps the output formatter
# ---------------------------------------------------------------------------

def apply_confidence_modifier(node_fn: NodeFn, trait: Trait) -> NodeFn:
    """
    Wraps the output formatter node.

    High confidence (>0.7): sets output_style='assertive' — suppress hedging.
    Medium (0.4–0.7): sets output_style='neutral'.
    Low (<0.4): sets output_style='tentative' — add explicit uncertainty markers.
    """

    @wraps(node_fn)
    async def wrapper(state: dict, config: RunnableConfig | None = None) -> dict:
        try:
            result = await node_fn(state, config)

            if trait.intensity > 0.7:
                updated = _log_trait_decision(result, "confidence", "assertive", "high confidence — hedging suppressed")
                return {**updated, "output_style": "assertive"}

            if trait.intensity < 0.4:
                updated = _log_trait_decision(result, "confidence", "tentative", "low confidence — uncertainty markers enabled")
                return {**updated, "output_style": "tentative"}

            updated = _log_trait_decision(result, "confidence", "neutral", "medium confidence — neutral output style")
            return {**updated, "output_style": "neutral"}

        except Exception as exc:
            logger.error("confidence modifier error: %s", exc, exc_info=True)
            updated = _log_trait_decision(state, "confidence", "error", str(exc))
            return await node_fn(updated, config)

    return wrapper


# ---------------------------------------------------------------------------
# Modifier dispatch map — keyed by trait name
# ---------------------------------------------------------------------------

MODIFIER_MAP = {
    "fear":       apply_fear_modifier,
    "courage":    apply_courage_modifier,
    "honesty":    apply_honesty_modifier,
    "creativity": apply_creativity_modifier,
    "confidence": apply_confidence_modifier,
}
