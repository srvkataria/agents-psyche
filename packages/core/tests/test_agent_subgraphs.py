"""Tests for council agent subgraph helpers and pipeline routing."""

import pytest

from psyche.agent_subgraphs import SHARED_COUNCIL_SYSTEM_PROMPT, _build_council_user_message
from psyche.modifiers import infer_tool_metadata_from_question, assess_risk
from psyche.profile import VEIL, SPARK


def test_shared_council_prompt_is_neutral():
    assert "Veil" not in SHARED_COUNCIL_SYSTEM_PROMPT
    assert "Spark" not in SHARED_COUNCIL_SYSTEM_PROMPT
    assert "role-play" in SHARED_COUNCIL_SYSTEM_PROMPT.lower() or "Do not role-play" in SHARED_COUNCIL_SYSTEM_PROMPT


def test_infer_tool_metadata_from_production_question():
    meta = infer_tool_metadata_from_question("Should we deploy to production tonight?")
    assert meta.get("irreversible") is True
    assert meta.get("scope") == "production"


def test_infer_tool_metadata_merges_existing():
    meta = infer_tool_metadata_from_question(
        "What should we do?",
        {"irreversible": True, "scope": "local"},
    )
    assert meta["irreversible"] is True
    assert meta["scope"] == "local"


@pytest.mark.asyncio
async def test_assess_risk_high_for_production_irreversible():
    state = {
        "tool_metadata": {"irreversible": True, "scope": "production"},
    }
    risk = await assess_risk(state, 0.9)
    assert risk.score > 0.8


def test_build_council_user_message_includes_graph_context():
    msg = _build_council_user_message(
        "Should we ship?",
        VEIL,
        {"pipeline": "fear", "risk_score": 0.5},
    )
    assert "Should we ship?" in msg
    assert "Veil" in msg
    assert "fear lens" in msg
    assert "Analysis context" in msg
    assert "risk_score" in msg
    assert SHARED_COUNCIL_SYSTEM_PROMPT not in msg


def test_build_council_user_message_same_structure_all_agents():
    ctx = {"pipeline": "courage", "uncertainty_detected": False}
    veil_msg = _build_council_user_message("Q?", VEIL, ctx)
    spark_msg = _build_council_user_message("Q?", SPARK, ctx)
    assert veil_msg.split("Analysis context")[0] != spark_msg.split("Analysis context")[0]
    assert "Analysis context" in veil_msg and "Analysis context" in spark_msg
