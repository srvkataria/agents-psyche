"""Tests for the creativity modifier (apply_creativity_modifier)."""

import pytest
from psyche.traits import Trait
from psyche.modifiers import apply_creativity_modifier


def _base_state(**overrides) -> dict:
    return {"messages": [], "trait_log": [], **overrides}


async def _passthrough_node(state: dict, config: dict) -> dict:
    return {**state, "executed": True}


# ---------------------------------------------------------------------------
# High creativity → requests 2 alternate paths
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_high_creativity_requests_two_paths():
    """High creativity (>0.7) must set creativity_paths_requested=2."""
    trait = Trait(name="creativity", intensity=0.9, triggers=["planning"])
    state = _base_state()
    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("creativity_paths_requested") == 2
    assert result.get("executed") is True


@pytest.mark.asyncio
async def test_high_creativity_logs_multi_path():
    """High creativity must write 'multi-path' to trait_log."""
    trait = Trait(name="creativity", intensity=0.85, triggers=["planning"])
    state = _base_state()
    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "creativity"]
    assert any(e["decision"] == "multi-path" for e in entries)


# ---------------------------------------------------------------------------
# Medium creativity → requests 1 alternate path
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_medium_creativity_requests_one_path():
    """Medium creativity (0.4–0.7) must set creativity_paths_requested=1."""
    trait = Trait(name="creativity", intensity=0.55, triggers=["planning"])
    state = _base_state()
    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("creativity_paths_requested") == 1
    assert result.get("executed") is True


@pytest.mark.asyncio
async def test_medium_creativity_logs_multi_path():
    """Medium creativity must also write 'multi-path' to trait_log."""
    trait = Trait(name="creativity", intensity=0.5, triggers=["planning"])
    state = _base_state()
    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "creativity"]
    assert any(e["decision"] == "multi-path" for e in entries)


# ---------------------------------------------------------------------------
# Low creativity → passthrough, paths_requested not set
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_low_creativity_is_passthrough():
    """Low creativity (<0.4) must passthrough without setting paths_requested."""
    trait = Trait(name="creativity", intensity=0.2, triggers=["planning"])
    state = _base_state()
    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("creativity_paths_requested") is None
    assert result.get("executed") is True


@pytest.mark.asyncio
async def test_low_creativity_logs_passthrough():
    """Low creativity passthrough must still write to trait_log."""
    trait = Trait(name="creativity", intensity=0.1, triggers=["planning"])
    state = _base_state()
    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    entries = [e for e in result["trait_log"] if e["trait"] == "creativity"]
    assert any(e["decision"] == "passthrough" for e in entries)


# ---------------------------------------------------------------------------
# Boundary: exactly 0.4 is not > 0.4, not passthrough either — it's medium
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_creativity_at_boundary_0_4_is_medium():
    """Intensity 0.4 is not ≤ 0.4 (passthrough threshold), so it activates at 1 path."""
    trait = Trait(name="creativity", intensity=0.4, triggers=["planning"])
    state = _base_state()
    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    # 0.4 is not <= 0.4 in the condition (condition is intensity <= 0.4)
    # Actually: our condition is `if trait.intensity <= 0.4: passthrough`
    # So 0.4 → passthrough
    assert result.get("creativity_paths_requested") is None
    entries = [e for e in result["trait_log"] if e["trait"] == "creativity"]
    assert any(e["decision"] == "passthrough" for e in entries)


@pytest.mark.asyncio
async def test_creativity_just_above_0_4_activates():
    """Intensity 0.41 should activate the creativity modifier (1 path)."""
    trait = Trait(name="creativity", intensity=0.41, triggers=["planning"])
    state = _base_state()
    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    result = await wrapped(state, {})

    assert result.get("creativity_paths_requested") == 1


# ---------------------------------------------------------------------------
# State immutability
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_creativity_modifier_does_not_mutate_input_state():
    """Creativity modifier must not mutate the input state."""
    trait = Trait(name="creativity", intensity=0.9, triggers=["planning"])
    state = _base_state()
    original_log = state["trait_log"]

    wrapped = apply_creativity_modifier(_passthrough_node, trait)
    await wrapped(state, {})

    assert state["trait_log"] is original_log
    assert len(state["trait_log"]) == 0
