"""Tests for the confidence modifier (apply_confidence_modifier)."""

import pytest
from psyche.traits import Trait
from psyche.modifiers import apply_confidence_modifier


def _base_state(**overrides) -> dict:
    return {"messages": [], "trait_log": [], **overrides}


async def _passthrough_node(state: dict, config: dict) -> dict:
    return {**state, "executed": True}


# ---------------------------------------------------------------------------
# High confidence → assertive output style
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_high_confidence_sets_assertive_style():
    """High confidence (>0.7) must set output_style='assertive'."""
    trait = Trait(name="confidence", intensity=0.9, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("output_style") == "assertive"
    assert result.get("executed") is True


@pytest.mark.asyncio
async def test_high_confidence_logs_assertive():
    """High confidence must write 'assertive' decision to trait_log."""
    trait = Trait(name="confidence", intensity=0.8, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "confidence"]
    assert any(e["decision"] == "assertive" for e in entries)


# ---------------------------------------------------------------------------
# Medium confidence → neutral output style
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_medium_confidence_sets_neutral_style():
    """Medium confidence (0.4–0.7) must set output_style='neutral'."""
    trait = Trait(name="confidence", intensity=0.5, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("output_style") == "neutral"


@pytest.mark.asyncio
async def test_medium_confidence_logs_neutral():
    """Medium confidence must write 'neutral' decision to trait_log."""
    trait = Trait(name="confidence", intensity=0.6, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "confidence"]
    assert any(e["decision"] == "neutral" for e in entries)


# ---------------------------------------------------------------------------
# Low confidence → tentative output style
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_low_confidence_sets_tentative_style():
    """Low confidence (<0.4) must set output_style='tentative'."""
    trait = Trait(name="confidence", intensity=0.2, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("output_style") == "tentative"


@pytest.mark.asyncio
async def test_low_confidence_logs_tentative():
    """Low confidence must write 'tentative' decision to trait_log."""
    trait = Trait(name="confidence", intensity=0.1, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "confidence"]
    assert any(e["decision"] == "tentative" for e in entries)


# ---------------------------------------------------------------------------
# Boundary values
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_confidence_at_exactly_0_7_is_neutral():
    """Intensity exactly 0.7 is not > 0.7, so it should be neutral."""
    trait = Trait(name="confidence", intensity=0.7, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("output_style") == "neutral"


@pytest.mark.asyncio
async def test_confidence_just_above_0_7_is_assertive():
    """Intensity 0.71 is > 0.7, so it should be assertive."""
    trait = Trait(name="confidence", intensity=0.71, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("output_style") == "assertive"


@pytest.mark.asyncio
async def test_confidence_at_exactly_0_4_is_neutral():
    """Intensity exactly 0.4 is not < 0.4, so it should be neutral."""
    trait = Trait(name="confidence", intensity=0.4, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("output_style") == "neutral"


@pytest.mark.asyncio
async def test_confidence_just_below_0_4_is_tentative():
    """Intensity 0.39 is < 0.4, so it should be tentative."""
    trait = Trait(name="confidence", intensity=0.39, triggers=["output"])
    state = _base_state()
    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("output_style") == "tentative"


# ---------------------------------------------------------------------------
# All styles produce an executed=True (node runs first)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_confidence_node_always_executes():
    """The wrapped node must always execute for all intensity values."""
    for intensity in [0.1, 0.5, 0.9]:
        trait = Trait(name="confidence", intensity=intensity, triggers=["output"])
        state = _base_state()
        wrapped = apply_confidence_modifier(_passthrough_node, trait)
        result = await wrapped(state, {})
        assert result.get("executed") is True, f"Failed at intensity={intensity}"


# ---------------------------------------------------------------------------
# State immutability
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_confidence_modifier_does_not_mutate_input_state():
    """Confidence modifier must not mutate the input state dict."""
    trait = Trait(name="confidence", intensity=0.9, triggers=["output"])
    state = _base_state()
    original_log = state["trait_log"]

    wrapped = apply_confidence_modifier(_passthrough_node, trait)
    await wrapped(state, {})

    assert state["trait_log"] is original_log
    assert len(state["trait_log"]) == 0
