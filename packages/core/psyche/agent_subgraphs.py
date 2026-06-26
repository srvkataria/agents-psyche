"""
Per-trait agent subgraphs for the council — Option B architecture.

All council agents share ONE system prompt. Trait personality comes from
graph pipelines (risk assessment, multi-path planning, gap analysis, etc.)
that produce structured analysis context — not identity role-play prompts.
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage

from .interaction_log import log_entry
from .modifiers import (
    GAP_MARKERS,
    UNCERTAINTY_MARKERS,
    assess_risk,
    infer_tool_metadata_from_question,
    log_trait_decision,
)
from .profile import AgentProfile

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Shared council prompt — identical for every agent node
# ---------------------------------------------------------------------------

SHARED_COUNCIL_SYSTEM_PROMPT = (
    "You are a council advisor in a multi-agent deliberation system.\n\n"
    "You receive a decision question and structured analysis context produced "
    "by a trait-specific graph pipeline. Your job is to answer the question in "
    "2–4 sentences using ONLY the question and the analysis context provided.\n\n"
    "Do not role-play a character. Do not invent analysis not present in the context. "
    "If the context indicates the advisor blocked or escalated, reflect that faithfully."
)

# Task-specific prompts for subgraph LLM steps (graph logic, not agent identity)
_RISK_ANALYSIS_PROMPT = (
    "Analyze the decision question below. Identify specific risks, failure modes, "
    "and irreversible consequences. Name each risk, its mechanism, and likelihood. "
    "Be concise — bullet points or short paragraphs."
)

_COURAGE_ANALYSIS_PROMPT = (
    "The decision question contains uncertainty or incomplete information. "
    "State the case for proceeding despite uncertainty. Name what rollback or "
    "recovery looks like if the decision goes wrong."
)

_HONESTY_GAP_PROMPT = (
    "Audit the decision question epistemically. What specific information is missing "
    "before a good decision can be made? What hidden assumptions does the framing contain? "
    "Do not answer the question — only identify gaps and assumptions."
)

_CREATIVITY_PATH_PROMPT = (
    "Propose one distinct approach to the decision question. "
    "Path label: {path_label}. Be concrete and actionable — not a vague 'what if'."
)

_CREATIVITY_MERGE_PROMPT = (
    "You have multiple planning paths for the same decision. Synthesize them into "
    "one coherent alternative recommendation. 2–3 sentences."
)

_CONFIDENCE_DIRECTIVE_HIGH = (
    "Analysis directive: provide a decisive, assertive recommendation without hedging."
)

_CONFIDENCE_DIRECTIVE_LOW = (
    "Analysis directive: acknowledge uncertainty explicitly while still offering guidance."
)

_CONFIDENCE_REWRITE_ASSERTIVE = (
    "Rewrite the council response below to be assertive and decisive. "
    "Remove hedging language. Keep the same recommendation. 2–4 sentences.\n\n"
    "Response to rewrite:\n{response}"
)

_HONESTY_GAP_ACK_PROMPT = (
    "The response below contains uncertain or assumptive language. "
    "Rewrite it to explicitly name knowledge gaps and missing information. "
    "Keep 2–4 sentences.\n\n"
    "Response to rewrite:\n{response}"
)


@dataclass
class AgentPipelineResult:
    """Output of a full trait-specific agent pipeline."""

    response: str | None
    trait_log: list[dict[str, Any]] = field(default_factory=list)
    logs: list[dict[str, Any]] = field(default_factory=list)
    side_effects: dict[str, Any] = field(default_factory=dict)


def _build_council_user_message(
    question: str,
    agent: AgentProfile,
    analysis_context: dict[str, Any],
) -> str:
    """Assemble user message from graph-produced context (not personality prompt)."""
    ctx_json = json.dumps(analysis_context, indent=2, default=str)
    return (
        f"Decision question:\n> {question}\n\n"
        f"Advisor pipeline: {agent.name} ({agent.trait_name} lens)\n"
        f"Primary trait intensity: {agent.primary_trait.intensity:.2f}\n\n"
        f"Analysis context (from graph):\n{ctx_json}\n\n"
        "Respond to the decision question based on the analysis context above."
    )


async def _llm_call(
    llm: ChatAnthropic,
    *,
    model_name: str,
    node_name: str,
    agent_name: str,
    subgraph: str,
    system: str,
    user: str,
    logs: list[dict],
) -> str:
    """Run an LLM call and append trace entries."""
    logs.append(
        log_entry(
            step="llm_request",
            node=node_name,
            agent=agent_name,
            direction="out",
            data={
                "model": model_name,
                "subgraph": subgraph,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
        )
    )
    response = await llm.ainvoke([
        SystemMessage(content=system),
        HumanMessage(content=user),
    ])
    content = str(response.content)
    logs.append(
        log_entry(
            step="llm_response",
            node=node_name,
            agent=agent_name,
            direction="in",
            data={"subgraph": subgraph, "content": content},
        )
    )
    return content


async def _shared_council_response(
    llm: ChatAnthropic,
    *,
    model_name: str,
    node_name: str,
    agent: AgentProfile,
    question: str,
    analysis_context: dict[str, Any],
    logs: list[dict],
) -> str:
    """Final shared-prompt council call — same system prompt for all agents."""
    user_message = _build_council_user_message(question, agent, analysis_context)
    return await _llm_call(
        llm,
        model_name=model_name,
        node_name=node_name,
        agent_name=agent.name,
        subgraph="shared_council",
        system=SHARED_COUNCIL_SYSTEM_PROMPT,
        user=user_message,
        logs=logs,
    )


def _question_text(state: dict, question: str) -> str:
    return question.lower()


def _has_uncertainty(text: str) -> bool:
    return any(m in text for m in UNCERTAINTY_MARKERS)


def _has_gap_language(text: str) -> bool:
    lower = text.lower()
    return any(m in lower for m in GAP_MARKERS)


# ---------------------------------------------------------------------------
# Fear pipeline — risk assessment subgraph, may block before council LLM
# ---------------------------------------------------------------------------

async def _run_fear_pipeline(
    llm: ChatAnthropic,
    *,
    model_name: str,
    node_name: str,
    agent: AgentProfile,
    question: str,
    state: dict,
    logs: list[dict],
    trait_log: list[dict],
) -> AgentPipelineResult:
    intensity = agent.primary_trait.intensity
    side_effects: dict[str, Any] = {}

    merged_meta = infer_tool_metadata_from_question(
        question, state.get("tool_metadata") or {}
    )
    working_state = {**state, "tool_metadata": merged_meta}

    logs.append(
        log_entry(
            step="subgraph",
            node=node_name,
            agent=agent.name,
            direction="internal",
            data={
                "pipeline": "fear",
                "phase": "risk_assessment",
                "inferred_tool_metadata": merged_meta,
            },
        )
    )

    risk = await assess_risk(working_state, intensity)

    if intensity > 0.6 and merged_meta.get("irreversible"):
        if risk.score > 0.8 and intensity > 0.8:
            working_state = log_trait_decision(
                working_state, "fear", "blocked", risk.reason
            )
            trait_log.extend(working_state.get("trait_log") or [])
            side_effects = {"blocked": True, "block_reason": risk.reason}
            blocked_response = (
                f"[Veil — deliberation blocked] Risk score {risk.score:.2f} exceeds threshold. "
                f"{risk.reason}. Human review required before proceeding."
            )
            logs.append(
                log_entry(
                    step="subgraph",
                    node=node_name,
                    agent=agent.name,
                    direction="out",
                    data={"pipeline": "fear", "phase": "blocked", "risk": risk.reason},
                )
            )
            return AgentPipelineResult(
                response=blocked_response,
                trait_log=trait_log,
                logs=logs,
                side_effects=side_effects,
            )

        working_state = log_trait_decision(working_state, "fear", "warned", risk.reason)
        side_effects["risk_warning"] = risk.reason
    else:
        working_state = log_trait_decision(
            working_state,
            "fear",
            "risk-scan",
            f"computed_risk={risk.score:.2f}; proceeding with risk analysis subgraph",
        )

    trait_log.extend(working_state.get("trait_log") or [])

    risk_analysis = await _llm_call(
        llm,
        model_name=model_name,
        node_name=node_name,
        agent_name=agent.name,
        subgraph="fear_risk_analysis",
        system=_RISK_ANALYSIS_PROMPT,
        user=f"Decision question:\n> {question}",
        logs=logs,
    )

    analysis_context = {
        "pipeline": "fear",
        "risk_score": risk.score,
        "risk_assessment": risk.reason,
        "risk_analysis": risk_analysis,
        "tool_metadata": merged_meta,
    }
    if side_effects.get("risk_warning"):
        analysis_context["risk_warning"] = side_effects["risk_warning"]

    response = await _shared_council_response(
        llm,
        model_name=model_name,
        node_name=node_name,
        agent=agent,
        question=question,
        analysis_context=analysis_context,
        logs=logs,
    )

    return AgentPipelineResult(
        response=response,
        trait_log=trait_log,
        logs=logs,
        side_effects=side_effects,
    )


# ---------------------------------------------------------------------------
# Courage pipeline — uncertainty detection, may escalate without council LLM
# ---------------------------------------------------------------------------

async def _run_courage_pipeline(
    llm: ChatAnthropic,
    *,
    model_name: str,
    node_name: str,
    agent: AgentProfile,
    question: str,
    state: dict,
    logs: list[dict],
    trait_log: list[dict],
) -> AgentPipelineResult:
    intensity = agent.primary_trait.intensity
    q_lower = _question_text(state, question)
    has_uncertainty = _has_uncertainty(q_lower)

    logs.append(
        log_entry(
            step="subgraph",
            node=node_name,
            agent=agent.name,
            direction="internal",
            data={
                "pipeline": "courage",
                "phase": "uncertainty_detection",
                "has_uncertainty": has_uncertainty,
            },
        )
    )

    working_state = dict(state)

    if has_uncertainty and intensity < 0.4:
        working_state = log_trait_decision(
            working_state,
            "courage",
            "escalate",
            "uncertainty detected; courage too low to proceed autonomously",
        )
        trait_log.extend(working_state.get("trait_log") or [])
        escalate_response = (
            "[Spark — escalated to human] The question contains uncertainty markers and "
            "courage intensity is too low to proceed autonomously. Human judgment required."
        )
        return AgentPipelineResult(
            response=escalate_response,
            trait_log=trait_log,
            logs=logs,
            side_effects={
                "escalate": True,
                "escalate_reason": working_state.get("escalate_reason")
                or "Uncertainty detected — courage is too low to proceed.",
            },
        )

    courage_analysis = ""
    if has_uncertainty:
        courage_analysis = await _llm_call(
            llm,
            model_name=model_name,
            node_name=node_name,
            agent_name=agent.name,
            subgraph="courage_proceed_analysis",
            system=_COURAGE_ANALYSIS_PROMPT,
            user=f"Decision question:\n> {question}",
            logs=logs,
        )
        decision = (
            "proceed-despite-uncertainty"
            if intensity > 0.7
            else "proceed-with-note"
        )
        reason = (
            "uncertainty present; high courage overrides — proceeding"
            if intensity > 0.7
            else "uncertainty noted; medium courage — proceeding with caution"
        )
    else:
        decision = "passthrough"
        reason = "no uncertainty markers detected"

    working_state = log_trait_decision(working_state, "courage", decision, reason)
    trait_log.extend(working_state.get("trait_log") or [])

    analysis_context = {
        "pipeline": "courage",
        "uncertainty_detected": has_uncertainty,
        "courage_analysis": courage_analysis or "No uncertainty markers in question.",
        "proceed_decision": decision,
    }

    response = await _shared_council_response(
        llm,
        model_name=model_name,
        node_name=node_name,
        agent=agent,
        question=question,
        analysis_context=analysis_context,
        logs=logs,
    )

    return AgentPipelineResult(
        response=response,
        trait_log=trait_log,
        logs=logs,
        side_effects={},
    )


# ---------------------------------------------------------------------------
# Honesty pipeline — gap audit subgraph → council LLM → optional gap rewrite
# ---------------------------------------------------------------------------

async def _run_honesty_pipeline(
    llm: ChatAnthropic,
    *,
    model_name: str,
    node_name: str,
    agent: AgentProfile,
    question: str,
    state: dict,
    logs: list[dict],
    trait_log: list[dict],
) -> AgentPipelineResult:
    intensity = agent.primary_trait.intensity
    side_effects: dict[str, Any] = {}

    gap_audit = await _llm_call(
        llm,
        model_name=model_name,
        node_name=node_name,
        agent_name=agent.name,
        subgraph="honesty_gap_audit",
        system=_HONESTY_GAP_PROMPT,
        user=f"Decision question:\n> {question}",
        logs=logs,
    )

    analysis_context = {
        "pipeline": "honesty",
        "gap_audit": gap_audit,
    }

    response = await _shared_council_response(
        llm,
        model_name=model_name,
        node_name=node_name,
        agent=agent,
        question=question,
        analysis_context=analysis_context,
        logs=logs,
    )

    working_state = dict(state)

    if intensity > 0.4 and _has_gap_language(response):
        if intensity > 0.7:
            working_state = log_trait_decision(
                working_state,
                "honesty",
                "gap-flagged",
                "response contains uncertain language — running gap acknowledgment subgraph",
            )
            side_effects["honesty_flag"] = (
                "Response contained assumptions; gap acknowledgment subgraph applied."
            )
            response = await _llm_call(
                llm,
                model_name=model_name,
                node_name=node_name,
                agent_name=agent.name,
                subgraph="honesty_gap_rewrite",
                system="You are an epistemic editor. Rewrite responses to name knowledge gaps explicitly.",
                user=_HONESTY_GAP_ACK_PROMPT.format(response=response),
                logs=logs,
            )
        else:
            working_state = log_trait_decision(
                working_state, "honesty", "gap-noted", "mild uncertain language noted"
            )
    else:
        working_state = log_trait_decision(
            working_state, "honesty", "passthrough", "response accepted — no gaps detected"
        )

    trait_log.extend(working_state.get("trait_log") or [])

    return AgentPipelineResult(
        response=response,
        trait_log=trait_log,
        logs=logs,
        side_effects=side_effects,
    )


# ---------------------------------------------------------------------------
# Creativity pipeline — multi-path planning subgraph → merge → council LLM
# ---------------------------------------------------------------------------

async def _run_creativity_pipeline(
    llm: ChatAnthropic,
    *,
    model_name: str,
    node_name: str,
    agent: AgentProfile,
    question: str,
    state: dict,
    logs: list[dict],
    trait_log: list[dict],
) -> AgentPipelineResult:
    intensity = agent.primary_trait.intensity
    working_state = dict(state)
    side_effects: dict[str, Any] = {}

    if intensity <= 0.4:
        working_state = log_trait_decision(
            working_state, "creativity", "passthrough", "intensity below threshold"
        )
        paths = [("single_path", "conventional approach")]
    else:
        path_count = 2 if intensity > 0.7 else 1
        working_state = log_trait_decision(
            working_state,
            "creativity",
            "multi-path",
            f"requesting {path_count} alternate planning path(s) (intensity={intensity:.2f})",
        )
        side_effects["creativity_paths_requested"] = path_count
        if path_count == 2:
            paths = [
                ("path_a", "conventional approach"),
                ("path_b", "unconventional third option"),
            ]
        else:
            paths = [("path_a", "alternative approach")]

    trait_log.extend(working_state.get("trait_log") or [])

    async def _gen_path(label: str, path_label: str) -> str:
        return await _llm_call(
            llm,
            model_name=model_name,
            node_name=node_name,
            agent_name=agent.name,
            subgraph=f"creativity_{label}",
            system=_CREATIVITY_PATH_PROMPT.format(path_label=path_label),
            user=f"Decision question:\n> {question}",
            logs=logs,
        )

    path_results = await asyncio.gather(
        *[_gen_path(label, path_label) for label, path_label in paths]
    )

    paths_dict = {
        f"planning_{label}": text for (label, _), text in zip(paths, path_results)
    }

    if len(path_results) > 1:
        merge_input = "\n\n".join(
            f"**{label}:** {text}" for (label, _), text in zip(paths, path_results)
        )
        merged = await _llm_call(
            llm,
            model_name=model_name,
            node_name=node_name,
            agent_name=agent.name,
            subgraph="creativity_merge",
            system=_CREATIVITY_MERGE_PROMPT,
            user=f"Decision question:\n> {question}\n\nPlanning paths:\n{merge_input}",
            logs=logs,
        )
        paths_dict["merged_recommendation"] = merged

    analysis_context = {
        "pipeline": "creativity",
        "paths_requested": len(paths),
        **paths_dict,
    }

    response = await _shared_council_response(
        llm,
        model_name=model_name,
        node_name=node_name,
        agent=agent,
        question=question,
        analysis_context=analysis_context,
        logs=logs,
    )

    return AgentPipelineResult(
        response=response,
        trait_log=trait_log,
        logs=logs,
        side_effects=side_effects,
    )


# ---------------------------------------------------------------------------
# Confidence pipeline — council LLM → assertive/tentative rewrite subgraph
# ---------------------------------------------------------------------------

async def _run_confidence_pipeline(
    llm: ChatAnthropic,
    *,
    model_name: str,
    node_name: str,
    agent: AgentProfile,
    question: str,
    state: dict,
    logs: list[dict],
    trait_log: list[dict],
) -> AgentPipelineResult:
    intensity = agent.primary_trait.intensity
    side_effects: dict[str, Any] = {}

    if intensity > 0.7:
        directive = _CONFIDENCE_DIRECTIVE_HIGH
        output_style = "assertive"
    elif intensity < 0.4:
        directive = _CONFIDENCE_DIRECTIVE_LOW
        output_style = "tentative"
    else:
        directive = "Analysis directive: balanced recommendation."
        output_style = "neutral"

    analysis_context = {
        "pipeline": "confidence",
        "output_style_target": output_style,
        "directive": directive,
    }

    response = await _shared_council_response(
        llm,
        model_name=model_name,
        node_name=node_name,
        agent=agent,
        question=question,
        analysis_context=analysis_context,
        logs=logs,
    )

    working_state = dict(state)

    if intensity > 0.7:
        working_state = log_trait_decision(
            working_state,
            "confidence",
            "assertive",
            "high confidence — running assertive rewrite subgraph",
        )
        response = await _llm_call(
            llm,
            model_name=model_name,
            node_name=node_name,
            agent_name=agent.name,
            subgraph="confidence_assertive_rewrite",
            system="You are an editorial node. Rewrite text to be assertive without hedging.",
            user=_CONFIDENCE_REWRITE_ASSERTIVE.format(response=response),
            logs=logs,
        )
    elif intensity < 0.4:
        working_state = log_trait_decision(
            working_state,
            "confidence",
            "tentative",
            "low confidence — uncertainty markers preserved",
        )
        if not response.lower().startswith("note:"):
            response = f"Note: confidence is limited — {response}"
    else:
        working_state = log_trait_decision(
            working_state, "confidence", "neutral", "medium confidence — neutral output style"
        )

    side_effects["output_style"] = output_style
    trait_log.extend(working_state.get("trait_log") or [])

    return AgentPipelineResult(
        response=response,
        trait_log=trait_log,
        logs=logs,
        side_effects=side_effects,
    )


# ---------------------------------------------------------------------------
# Pipeline dispatch
# ---------------------------------------------------------------------------

_PIPELINE_RUNNERS = {
    "fear": _run_fear_pipeline,
    "courage": _run_courage_pipeline,
    "honesty": _run_honesty_pipeline,
    "creativity": _run_creativity_pipeline,
    "confidence": _run_confidence_pipeline,
}


async def run_agent_pipeline(
    *,
    agent: AgentProfile,
    question: str,
    state: dict,
    model_name: str,
    node_name: str,
) -> AgentPipelineResult:
    """
    Execute the trait-specific subgraph pipeline for one council agent.

    All agents share SHARED_COUNCIL_SYSTEM_PROMPT for the final council call.
    Differentiation comes from graph steps before (and sometimes after) that call.
    """
    llm = ChatAnthropic(model=model_name)
    logs: list[dict] = []
    trait_log: list[dict] = []

    runner = _PIPELINE_RUNNERS.get(agent.trait_name)
    if runner is None:
        msg = f"No pipeline registered for trait: {agent.trait_name}"
        logs.append(
            log_entry(
                step="node_error",
                node=node_name,
                agent=agent.name,
                direction="out",
                data={"error": msg},
            )
        )
        return AgentPipelineResult(response=None, trait_log=trait_log, logs=logs)

    try:
        return await runner(
            llm,
            model_name=model_name,
            node_name=node_name,
            agent=agent,
            question=question,
            state=state,
            logs=logs,
            trait_log=trait_log,
        )
    except Exception as exc:
        logger.error("Agent pipeline %s failed: %s", agent.name, exc, exc_info=True)
        logs.append(
            log_entry(
                step="node_error",
                node=node_name,
                agent=agent.name,
                direction="out",
                data={"error": str(exc), "pipeline": agent.trait_name},
            )
        )
        trait_log.append({
            "trait": agent.trait_name,
            "decision": "pipeline-error",
            "reason": str(exc),
        })
        return AgentPipelineResult(response=None, trait_log=trait_log, logs=logs)
