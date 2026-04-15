"""
Shared state schema for all Psyche agents.

All agents use PsycheState as their base state. Extend it by adding new
keys — never replace or remove existing keys without updating all agents.

State is always immutable: return {**state, "key": value}, never mutate in-place.
"""

from __future__ import annotations

from typing import Annotated, Any
from typing_extensions import TypedDict

from langgraph.graph.message import add_messages


class PsycheState(TypedDict, total=False):
    """
    Base state shared across all Psyche agents and the council graph.

    Fields
    ------
    messages
        Conversation history. Uses LangGraph's add_messages reducer so new
        messages are appended rather than replaced on each node update.

    trait_profile
        Serialised trait intensities: {"fear": 0.9, "courage": 0.2, ...}
        Set once by the council supervisor before worker nodes run.

    trait_log
        Append-only audit trail of trait decisions:
        [{"trait": "fear", "decision": "blocked", "reason": "...", "timestamp": "..."}]
        Every modifier MUST append an entry here — it is the primary debugging surface.

    tool_metadata
        Metadata about the pending tool call. Modifiers read this to decide
        whether to allow, warn, or block.
        Example: {"irreversible": True, "scope": "production"}

    risk_warning
        Human-readable warning string set by the fear modifier when intensity
        is in the medium range (0.6–0.8) and an irreversible action is detected.

    blocked
        Set to True by the fear modifier when a high-risk irreversible action
        is attempted at high intensity (>0.8). The node is not executed.

    block_reason
        Explanation for why execution was blocked, written by the fear modifier.

    escalate
        Set to True by the courage modifier when uncertainty is high and
        courage is too low to proceed autonomously.

    escalate_reason
        Explanation for escalation, written by the courage modifier.

    honesty_flag
        Warning text set by the honesty modifier when the response contains
        unacknowledged assumptions or gaps.

    output_style
        Set by the confidence modifier: "assertive" | "neutral" | "tentative"

    creativity_paths_requested
        Integer set by the creativity modifier indicating how many alternate
        planning paths should be generated (1 or 2).

    council_responses
        Collected responses from each council worker agent:
        {"nyx": "...", "ares": "...", ...}
        Populated by the council orchestrator after parallel worker execution.

    synthesis
        Prism's final synthesised verdict. Set by the synthesis node.
    """

    messages: Annotated[list, add_messages]
    trait_profile: dict[str, float]
    trait_log: list[dict[str, Any]]
    tool_metadata: dict[str, Any]
    risk_warning: str | None
    blocked: bool
    block_reason: str | None
    escalate: bool
    escalate_reason: str | None
    honesty_flag: str | None
    output_style: str | None
    creativity_paths_requested: int | None
    council_responses: dict[str, str | None]
    synthesis: str | None


def empty_state() -> PsycheState:
    """Return a minimal valid PsycheState with safe defaults."""
    return PsycheState(
        messages=[],
        trait_profile={},
        trait_log=[],
        tool_metadata={},
        risk_warning=None,
        blocked=False,
        block_reason=None,
        escalate=False,
        escalate_reason=None,
        honesty_flag=None,
        output_style=None,
        creativity_paths_requested=None,
        council_responses={},
        synthesis=None,
    )
