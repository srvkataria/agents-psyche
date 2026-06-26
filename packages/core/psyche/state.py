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


def _merge_dicts(left: dict | None, right: dict | None) -> dict:
    return {**(left or {}), **(right or {})}


def _append_lists(left: list | None, right: list | None) -> list:
    return (left or []) + (right or [])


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
        Append-only audit trail of trait decisions (merged across parallel nodes).

    interaction_log
        Full trace of data passed between graph nodes, modifiers, and LLM calls.
        Returned to the playground for the trace UI.

    tool_metadata
        Metadata about the pending tool call. Modifiers read this to decide
        whether to allow, warn, or block.

    council_responses
        Merged across parallel agent nodes: {"fear": "...", "courage": "...", ...}

    synthesis
        Prism's final synthesised verdict. Set by the synthesis node.
    """

    messages: Annotated[list, add_messages]
    trait_profile: dict[str, float]
    trait_log: Annotated[list[dict[str, Any]], _append_lists]
    interaction_log: Annotated[list[dict[str, Any]], _append_lists]
    tool_metadata: dict[str, Any]
    risk_warning: str | None
    blocked: bool
    block_reason: str | None
    escalate: bool
    escalate_reason: str | None
    honesty_flag: str | None
    output_style: str | None
    creativity_paths_requested: int | None
    council_responses: Annotated[dict[str, str | None], _merge_dicts]
    synthesis: str | None
    council_question: str


def empty_state() -> PsycheState:
    """Return a minimal valid PsycheState with safe defaults."""
    return PsycheState(
        messages=[],
        trait_profile={},
        trait_log=[],
        interaction_log=[],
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
        council_question="",
    )
