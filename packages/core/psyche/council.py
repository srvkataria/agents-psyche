"""
Multi-agent Council orchestration using LangGraph.

Architecture (Phase 1):
  User Input → run_council (parallel workers) → synthesize → END

The council runs all five agents concurrently. If an agent fails, the council
continues with remaining agents — Prism notes the absent voice in its synthesis.

Usage:
    from psyche import Council

    council = Council()
    result = await council.run("Should we deploy to production tonight?")
    print(result["synthesis"])
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END

from .profile import VEIL, SPARK, MIRROR, DRIFT, ANCHOR, AgentProfile, ALL_AGENTS
from .state import PsycheState, empty_state
from .traits import AGENT_IDENTITIES
from .modifiers import MODIFIER_MAP

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# System prompts — describe analytical *role*, not trait injection.
# Traits affect graph routing and modifiers, not these prompts.
# ---------------------------------------------------------------------------

AGENT_SYSTEM_PROMPTS: dict[str, str] = {
    "fear": (
        "You are Veil, a risk analyst in a decision council. "
        "What fear pulls over perception — you turn possibilities into threats so the council can see them clearly. "
        "Identify specific, named risks — not general worry. Focus on irreversible consequences, "
        "failure modes, and what could go wrong that others may be overlooking. "
        "Be precise: name the risk, name its mechanism, name its likelihood. "
        "2–4 sentences. No hedging — state the risk clearly."
    ),
    "courage": (
        "You are Spark, an action-oriented advisor in a decision council. "
        "You are the moment before action ignites — small but necessary. "
        "Articulate why proceeding is the right choice despite identified risks. "
        "Acknowledge real risks, then explain why the cost of inaction exceeds the cost of "
        "action. Name what rollback or recovery looks like. "
        "2–4 sentences. Be direct."
    ),
    "honesty": (
        "You are Mirror, an epistemic auditor in a decision council. "
        "You show what is, not what people want to see — no distortion. "
        "Identify what information is missing before a good decision can be made. "
        "Never manufacture certainty. Name the specific data or analysis that is absent. "
        "If the framing contains a hidden assumption, surface it. "
        "2–4 sentences. No fake confidence."
    ),
    "creativity": (
        "You are Drift, a lateral thinker in a decision council. "
        "You embody the willingness to leave the known path and see where it leads. "
        "Propose an unexpected third option that the original framing overlooked. "
        "The best creative option combines elements of both sides or reframes the constraint "
        "entirely. Name your option concretely — not as a vague 'what if' but as an "
        "actionable alternative. 2–4 sentences."
    ),
    "confidence": (
        "You are Anchor, a decisive closer in a decision council. "
        "You hold position under pressure — certainty that doesn't drift. "
        "Give a clear, assertive recommendation without equivocation. "
        "You may acknowledge complexity briefly, then commit to a direction. "
        "Your value is conviction — teams in motion need a clear signal. "
        "2–4 sentences. No hedging."
    ),
}

SYNTHESIS_SYSTEM_PROMPT = (
    "You are Prism, the synthesiser in a multi-agent decision council. "
    "You take all the distinct colors in and produce a single unified spectrum. "
    "You have received independent perspectives from five advisors: "
    "Veil (fear/risk), Spark (courage/action), Mirror (honesty/gaps), Drift (creativity/alternatives), and Anchor (confidence/conviction). "
    "Your role is to produce a final, concrete recommendation that: "
    "(1) references at least three advisors by name, "
    "(2) resolves the key tensions between their views, and "
    "(3) gives a specific, actionable verdict — not a 'it depends' answer. "
    "3–5 sentences."
)


# ---------------------------------------------------------------------------
# Council class
# ---------------------------------------------------------------------------

class Council:
    """
    Orchestrates the five-agent council using a LangGraph StateGraph.

    Parameters
    ----------
    model_name
        Anthropic model identifier. Defaults to PSYCHE_DEFAULT_MODEL env var
        or 'claude-sonnet-4-5'.
    agents
        List of AgentProfile instances. Defaults to the five canonical agents.
    """

    def __init__(
        self,
        model_name: str | None = None,
        agents: list[AgentProfile] | None = None,
    ) -> None:
        self.model_name = (
            model_name
            or os.getenv("PSYCHE_DEFAULT_MODEL", "claude-sonnet-4-5")
        )
        self.agents = agents or ALL_AGENTS
        self._graph = self._build_graph()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def run(self, question: str) -> dict[str, Any]:
        """
        Run the full council on the given question.

        Returns the final PsycheState with council_responses and synthesis populated.
        """
        initial = empty_state()
        initial["messages"] = [HumanMessage(content=question)]
        initial["trait_profile"] = {
            a.trait_name: a.primary_trait.intensity for a in self.agents
        }

        result = await self._graph.ainvoke(initial)
        return result

    def run_sync(self, question: str) -> dict[str, Any]:
        """Synchronous wrapper around run() for use in scripts."""
        return asyncio.run(self.run(question))

    # ------------------------------------------------------------------
    # Graph construction
    # ------------------------------------------------------------------

    def _build_graph(self) -> Any:
        graph = StateGraph(PsycheState)
        graph.add_node("run_council", self._run_council_node)
        graph.add_node("synthesize", self._synthesize_node)
        graph.set_entry_point("run_council")
        graph.add_edge("run_council", "synthesize")
        graph.add_edge("synthesize", END)
        return graph.compile()

    # ------------------------------------------------------------------
    # Node: run_council — executes all workers in parallel
    # ------------------------------------------------------------------

    async def _run_council_node(self, state: dict, config: dict) -> dict:
        question = ""
        messages = state.get("messages") or []
        if messages:
            last = messages[-1]
            question = last.content if hasattr(last, "content") else str(last.get("content", ""))

        tasks = [
            self._run_agent(agent, question, state, config)
            for agent in self.agents
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        council_responses: dict[str, str | None] = {}
        trait_log: list[dict] = list(state.get("trait_log") or [])

        for agent, result in zip(self.agents, results):
            if isinstance(result, Exception):
                logger.error("Council agent %s failed: %s", agent.name, result)
                council_responses[agent.trait_name] = None
                trait_log.append({
                    "trait": agent.trait_name,
                    "decision": "agent-error",
                    "reason": str(result),
                    "timestamp": _now_iso(),
                })
            else:
                council_responses[agent.trait_name] = result
                trait_log.append({
                    "trait": agent.trait_name,
                    "decision": "responded",
                    "reason": f"Response length: {len(result or '')} chars",
                    "timestamp": _now_iso(),
                })

        return {**state, "council_responses": council_responses, "trait_log": trait_log}

    async def _run_agent(
        self,
        agent: AgentProfile,
        question: str,
        state: dict,
        config: dict,
    ) -> str:
        """Run a single agent with its primary modifier applied."""
        llm = ChatAnthropic(model=self.model_name)
        system_prompt = AGENT_SYSTEM_PROMPTS[agent.trait_name]

        async def _base_node(s: dict, c: dict) -> dict:
            response = await llm.ainvoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=question),
            ])
            return {**s, "_agent_response": response.content}

        modifier_fn = MODIFIER_MAP[agent.trait_name]
        wrapped = modifier_fn(_base_node, agent.primary_trait)

        result = await wrapped(state, config)
        return result.get("_agent_response", "")

    # ------------------------------------------------------------------
    # Node: synthesize — Prism produces the final verdict
    # ------------------------------------------------------------------

    async def _synthesize_node(self, state: dict, config: dict) -> dict:
        llm = ChatAnthropic(model=self.model_name)
        council_responses = state.get("council_responses") or {}

        # Build the context for Prism
        voice_lines: list[str] = []
        absent_voices: list[str] = []

        for trait_name, response in council_responses.items():
            identity = AGENT_IDENTITIES[trait_name]
            agent_name = identity["name"]
            if response:
                voice_lines.append(f"**{agent_name} ({trait_name}):** {response}")
            else:
                absent_voices.append(agent_name)

        context = "\n\n".join(voice_lines)
        if absent_voices:
            context += f"\n\n*Note: {', '.join(absent_voices)} did not respond (error).*"

        messages = state.get("messages") or []
        question = ""
        if messages:
            first = messages[0]
            question = first.content if hasattr(first, "content") else str(first.get("content", ""))

        prompt = f"The council has been asked:\n\n> {question}\n\nCouncil responses:\n\n{context}"

        try:
            response = await llm.ainvoke([
                SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
                HumanMessage(content=prompt),
            ])
            synthesis = response.content
        except Exception as exc:
            logger.error("Prism synthesis failed: %s", exc, exc_info=True)
            synthesis = (
                "Synthesis unavailable due to an error. "
                "Review individual agent responses in council_responses."
            )

        return {**state, "synthesis": synthesis}


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()
