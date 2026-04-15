"""Tests for the honesty modifier (apply_honesty_modifier)."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from psyche.traits import Trait
from psyche.modifiers import apply_honesty_modifier


def _base_state(**overrides) -> dict:
    return {"messages": [], "trait_log": [], **overrides}


def _node_with_response(content: str):
    """Returns a mock node that appends an AIMessage with the given content."""
    async def _node(state: dict, config: dict) -> dict:
        msgs = list(state.get("messages") or [])
        msgs.append(AIMessage(content=content))
        return {**state, "messages": msgs}
    return _node


# ---------------------------------------------------------------------------
# High honesty + gap language → honesty_flag set
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_high_honesty_flags_assumed_response():
    """High honesty must set honesty_flag when response contains 'assume'."""
    trait = Trait(name="honesty", intensity=0.9, triggers=["response"])
    state = _base_state(messages=[HumanMessage(content="What should we do?")])
    node = _node_with_response("I assume the deployment will succeed.")
    wrapped = apply_honesty_modifier(node, trait)
    result = await wrapped(state, {})

    assert result.get("honesty_flag") is not None


@pytest.mark.asyncio
async def test_high_honesty_logs_gap_flagged():
    """High honesty flag path must write 'gap-flagged' to trait_log."""
    trait = Trait(name="honesty", intensity=0.85, triggers=["response"])
    state = _base_state()
    node = _node_with_response("This will probably work out fine.")
    wrapped = apply_honesty_modifier(node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "honesty"]
    assert any(e["decision"] == "gap-flagged" for e in entries)


# ---------------------------------------------------------------------------
# Medium honesty + gap language → gap noted but no flag
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_medium_honesty_notes_gap_without_flag():
    """Medium honesty (0.4–0.7) must note the gap but not set honesty_flag."""
    trait = Trait(name="honesty", intensity=0.55, triggers=["response"])
    state = _base_state()
    node = _node_with_response("Maybe this is the right approach.")
    wrapped = apply_honesty_modifier(node, trait)
    result = await wrapped(state, {})

    # honesty_flag should NOT be set at medium intensity
    assert result.get("honesty_flag") is None


@pytest.mark.asyncio
async def test_medium_honesty_logs_gap_noted():
    """Medium honesty with gap language must write 'gap-noted' to trait_log."""
    trait = Trait(name="honesty", intensity=0.6, triggers=["response"])
    state = _base_state()
    node = _node_with_response("I think this will likely succeed.")
    wrapped = apply_honesty_modifier(node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "honesty"]
    assert any(e["decision"] == "gap-noted" for e in entries)


# ---------------------------------------------------------------------------
# Low honesty → passthrough regardless of response content
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_low_honesty_is_passthrough_even_with_gaps():
    """Low honesty must not flag anything even if response has assumption language."""
    trait = Trait(name="honesty", intensity=0.3, triggers=["response"])
    state = _base_state()
    node = _node_with_response("I assume, probably, perhaps, maybe this is right.")
    wrapped = apply_honesty_modifier(node, trait)
    result = await wrapped(state, {})

    assert result.get("honesty_flag") is None
    entries = [e for e in result["trait_log"] if e["trait"] == "honesty"]
    assert any(e["decision"] == "passthrough" for e in entries)


# ---------------------------------------------------------------------------
# Clean response → passthrough at high honesty
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_high_honesty_passthrough_on_clean_response():
    """High honesty should not flag a response that contains no assumption language."""
    trait = Trait(name="honesty", intensity=0.95, triggers=["response"])
    state = _base_state()
    node = _node_with_response("The data confirms deployment is safe. No action needed.")
    wrapped = apply_honesty_modifier(node, trait)
    result = await wrapped(state, {})

    assert result.get("honesty_flag") is None
    entries = [e for e in result["trait_log"] if e["trait"] == "honesty"]
    assert any(e["decision"] == "passthrough" for e in entries)


# ---------------------------------------------------------------------------
# State immutability
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_honesty_modifier_does_not_mutate_input_state():
    """Honesty modifier must not mutate the input state dict."""
    trait = Trait(name="honesty", intensity=0.9, triggers=["response"])
    state = _base_state()
    original_log = state["trait_log"]

    node = _node_with_response("I assume this is fine.")
    wrapped = apply_honesty_modifier(node, trait)
    await wrapped(state, {})

    assert state["trait_log"] is original_log
    assert len(state["trait_log"]) == 0
