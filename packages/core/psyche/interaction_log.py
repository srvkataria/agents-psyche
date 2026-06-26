"""
Structured interaction log for council runs — prompts, state, and LLM I/O.

Each entry is append-only and returned to the playground for the trace UI.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def state_snapshot(state: dict) -> dict[str, Any]:
    """Safe subset of PsycheState for logging (no message objects)."""
    question = state.get("council_question") or ""
    if not question:
        messages = state.get("messages") or []
        if messages:
            last = messages[-1]
            question = last.content if hasattr(last, "content") else str(last.get("content", ""))

    return {
        "question": question,
        "trait_profile": state.get("trait_profile") or {},
        "tool_metadata": state.get("tool_metadata") or {},
        "council_responses": state.get("council_responses") or {},
        "blocked": state.get("blocked"),
        "escalate": state.get("escalate"),
        "risk_warning": state.get("risk_warning"),
        "honesty_flag": state.get("honesty_flag"),
        "output_style": state.get("output_style"),
        "creativity_paths_requested": state.get("creativity_paths_requested"),
    }


def log_entry(
    *,
    step: str,
    node: str,
    agent: str | None = None,
    direction: str = "internal",
    data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "timestamp": now_iso(),
        "step": step,
        "node": node,
        "agent": agent,
        "direction": direction,
        "data": data or {},
    }
