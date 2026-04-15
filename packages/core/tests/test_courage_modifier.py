"""Tests for the courage modifier (apply_courage_modifier)."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from psyche.traits import Trait
from psyche.modifiers import apply_courage_modifier


def _base_state(**overrides) -> dict:
    return {"messages": [], "trait_log": [], **overrides}


async def _passthrough_node(state: dict, config: dict) -> dict:
    return {**state, "executed": True}


# ---------------------------------------------------------------------------
# High courage + uncertainty → proceed despite uncertainty
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_high_courage_proceeds_despite_uncertainty():
    """High courage must execute the node even when uncertainty is detected."""
    trait = Trait(name="courage", intensity=0.9, triggers=["uncertainty"])
    state = _base_state(
        messages=[HumanMessage(content="I'm not sure about the outcome, it's unclear.")]
    )
    wrapped = apply_courage_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("executed") is True
    assert result.get("escalate") is not True


@pytest.mark.asyncio
async def test_high_courage_logs_proceed_despite_uncertainty():
    """High courage proceed decision must be logged."""
    trait = Trait(name="courage", intensity=0.85, triggers=["uncertainty"])
    state = _base_state(messages=[AIMessage(content="The result is unknown.")])
    wrapped = apply_courage_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "courage"]
    assert any(e["decision"] == "proceed-despite-uncertainty" for e in entries)


# ---------------------------------------------------------------------------
# Low courage + uncertainty → escalate
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_low_courage_escalates_on_uncertainty():
    """Low courage must set escalate=True when uncertainty is detected."""
    trait = Trait(name="courage", intensity=0.2, triggers=["uncertainty"])
    state = _base_state(
        messages=[HumanMessage(content="I don't know if this will work.")]
    )
    wrapped = apply_courage_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("escalate") is True
    assert result.get("escalate_reason") is not None
    assert result.get("executed") is not True  # node should not run


@pytest.mark.asyncio
async def test_low_courage_logs_escalate():
    """Low courage escalation must write an 'escalate' entry to trait_log."""
    trait = Trait(name="courage", intensity=0.1, triggers=["uncertainty"])
    state = _base_state(messages=[HumanMessage(content="No data available, uncertain.")])
    wrapped = apply_courage_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "courage"]
    assert any(e["decision"] == "escalate" for e in entries)


# ---------------------------------------------------------------------------
# Medium courage + uncertainty → note and proceed
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_medium_courage_proceeds_with_note():
    """Medium courage (0.4–0.7) must proceed but log the uncertainty."""
    trait = Trait(name="courage", intensity=0.5, triggers=["uncertainty"])
    state = _base_state(messages=[HumanMessage(content="It's unclear whether this is safe.")])
    wrapped = apply_courage_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("executed") is True
    assert result.get("escalate") is not True


@pytest.mark.asyncio
async def test_medium_courage_logs_proceed_with_note():
    """Medium courage proceed must be logged as 'proceed-with-note'."""
    trait = Trait(name="courage", intensity=0.55, triggers=["uncertainty"])
    state = _base_state(messages=[HumanMessage(content="Unknown outcome ahead.")])
    wrapped = apply_courage_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "courage"]
    assert any(e["decision"] == "proceed-with-note" for e in entries)


# ---------------------------------------------------------------------------
# No uncertainty detected → passthrough at any intensity
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_any_courage_passthrough_when_no_uncertainty():
    """When no uncertainty markers are present, any courage level should passthrough."""
    for intensity in [0.1, 0.5, 0.9]:
        trait = Trait(name="courage", intensity=intensity, triggers=["uncertainty"])
        state = _base_state(messages=[HumanMessage(content="The data is clear and complete.")])
        wrapped = apply_courage_modifier(_passthrough_node, trait)
        result = await wrapped(state, {})

        assert result.get("executed") is True, f"Failed at intensity={intensity}"
        assert result.get("escalate") is not True


@pytest.mark.asyncio
async def test_passthrough_logs_no_uncertainty():
    """Passthrough path must write a 'passthrough' entry to trait_log."""
    trait = Trait(name="courage", intensity=0.9, triggers=["uncertainty"])
    state = _base_state(messages=[HumanMessage(content="Everything is perfectly clear.")])
    wrapped = apply_courage_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "courage"]
    assert any(e["decision"] == "passthrough" for e in entries)


# ---------------------------------------------------------------------------
# Empty messages → no uncertainty, should passthrough
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_courage_with_empty_messages_is_passthrough():
    """Empty message list means no uncertainty — should passthrough."""
    trait = Trait(name="courage", intensity=0.1, triggers=["uncertainty"])
    state = _base_state(messages=[])
    wrapped = apply_courage_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("executed") is True


# ---------------------------------------------------------------------------
# State immutability
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_courage_modifier_does_not_mutate_input_state():
    """Courage modifier must not mutate the input state dict."""
    trait = Trait(name="courage", intensity=0.1, triggers=["uncertainty"])
    state = _base_state(messages=[HumanMessage(content="unknown outcome")])
    original_log = state["trait_log"]

    wrapped = apply_courage_modifier(_passthrough_node, trait)
    await wrapped(state, {})

    assert state["trait_log"] is original_log
    assert len(state["trait_log"]) == 0
