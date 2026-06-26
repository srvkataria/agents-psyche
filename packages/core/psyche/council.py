"""
Multi-agent Council orchestration using LangGraph.

Architecture:
  START → fan-out → [agent_fear, agent_courage, agent_honesty,
                      agent_creativity, agent_confidence] (parallel)
        → synthesize → END

Each agent runs a trait-specific subgraph pipeline (agent_subgraphs.py).
All agents share ONE council system prompt; traits affect graph logic.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any, Callable, Awaitable

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from .agent_subgraphs import SHARED_COUNCIL_SYSTEM_PROMPT, run_agent_pipeline
from .interaction_log import log_entry, state_snapshot
from .profile import AgentProfile, ALL_AGENTS
from .state import PsycheState, empty_state
from .traits import AGENT_IDENTITIES

logger = logging.getLogger(__name__)

SYNTHESIS_SYSTEM_PROMPT = (
    "You are Prism, the synthesiser in a multi-agent decision council. "
    "You take all the distinct colors in and produce a single unified spectrum. "
    "You have received independent perspectives from five advisors: "
    "Veil (fear/risk), Spark (courage/action), Mirror (honesty/gaps), Drift (creativity/alternatives), and Anchor (confidence/conviction). "
    "Their perspectives were produced by trait-specific graph pipelines — not personality prompts. "
    "Your role is to produce a final, concrete recommendation that: "
    "(1) references at least three advisors by name, "
    "(2) resolves the key tensions between their views, and "
    "(3) gives a specific, actionable verdict — not a 'it depends' answer. "
    "3–5 sentences."
)

NodeFn = Callable[[dict, RunnableConfig | None], Awaitable[dict]]


def _agent_node_name(trait_name: str) -> str:
    return f"agent_{trait_name}"


def _extract_question(state: dict) -> str:
    q = state.get("council_question")
    if q:
        return str(q)
    messages = state.get("messages") or []
    if not messages:
        return ""
    last = messages[-1]
    return last.content if hasattr(last, "content") else str(last.get("content", ""))


def _fan_out_payload(state: dict) -> dict:
    """State slice passed to each parallel agent via Send (full graph state is not inherited)."""
    question = _extract_question(state)
    return {
        "council_question": question,
        "trait_profile": state.get("trait_profile") or {},
        "tool_metadata": state.get("tool_metadata") or {},
    }


class Council:
    """Orchestrates five independent agent nodes and a synthesis node."""

    def __init__(
        self,
        model_name: str | None = None,
        agents: list[AgentProfile] | None = None,
    ) -> None:
        self.model_name = (
            model_name or os.getenv("PSYCHE_DEFAULT_MODEL", "claude-sonnet-4-5")
        )
        self.agents = agents or ALL_AGENTS
        self._graph = self._build_graph()

    async def run(self, question: str) -> dict[str, Any]:
        initial = empty_state()
        initial["council_question"] = question
        initial["messages"] = [HumanMessage(content=question)]
        initial["trait_profile"] = {
            a.trait_name: a.primary_trait.intensity for a in self.agents
        }
        initial["interaction_log"] = [
            log_entry(
                step="council_start",
                node="graph",
                direction="in",
                data={
                    "question": question,
                    "trait_profile": initial["trait_profile"],
                    "model": self.model_name,
                    "agents": [a.trait_name for a in self.agents],
                    "architecture": "shared_prompt_subgraphs",
                    "shared_system_prompt": SHARED_COUNCIL_SYSTEM_PROMPT,
                },
            )
        ]
        result = await self._graph.ainvoke(initial)
        return result

    def run_sync(self, question: str) -> dict[str, Any]:
        return asyncio.run(self.run(question))

    def _build_graph(self) -> Any:
        graph = StateGraph(PsycheState)

        for agent in self.agents:
            graph.add_node(
                _agent_node_name(agent.trait_name),
                self._make_agent_node(agent),
            )

        graph.add_node("synthesize", self._synthesize_node)

        graph.add_conditional_edges(
            START,
            self._fan_out_to_agents,
            [_agent_node_name(a.trait_name) for a in self.agents],
        )

        for agent in self.agents:
            graph.add_edge(_agent_node_name(agent.trait_name), "synthesize")

        graph.add_edge("synthesize", END)
        return graph.compile()

    def _fan_out_to_agents(self, state: dict) -> list[Send]:
        """Dispatch one LangGraph Send per agent — parallel independent nodes."""
        payload = _fan_out_payload(state)
        return [
            Send(_agent_node_name(agent.trait_name), payload)
            for agent in self.agents
        ]

    def _make_agent_node(self, agent: AgentProfile) -> NodeFn:
        node_name = _agent_node_name(agent.trait_name)

        async def node(state: dict, config: RunnableConfig | None = None) -> dict:
            question = _extract_question(state)
            logs: list[dict] = []

            if not question.strip():
                err = "Council question is empty — cannot invoke agent pipeline"
                logs.append(
                    log_entry(
                        step="node_error",
                        node=node_name,
                        agent=agent.name,
                        direction="out",
                        data={"error": err},
                    )
                )
                return {
                    "council_responses": {agent.trait_name: None},
                    "interaction_log": logs,
                    "trait_log": [{
                        "trait": agent.trait_name,
                        "decision": "agent-error",
                        "reason": err,
                        "timestamp": logs[-1]["timestamp"],
                    }],
                }

            logs.append(
                log_entry(
                    step="node_enter",
                    node=node_name,
                    agent=agent.name,
                    direction="in",
                    data={
                        "state_in": state_snapshot(state),
                        "primary_trait": agent.trait_name,
                        "trait_intensity": agent.primary_trait.intensity,
                        "all_traits": agent.trait_profile.to_dict(),
                        "pipeline": agent.trait_name,
                    },
                )
            )

            pipeline_result = await run_agent_pipeline(
                agent=agent,
                question=question,
                state=state,
                model_name=self.model_name,
                node_name=node_name,
            )

            logs.extend(pipeline_result.logs)

            for entry in pipeline_result.trait_log:
                logs.append(
                    log_entry(
                        step="modifier",
                        node=node_name,
                        agent=agent.name,
                        direction="internal",
                        data=entry,
                    )
                )

            response_text = pipeline_result.response
            side_effects = pipeline_result.side_effects

            if response_text is not None:
                logs.append(
                    log_entry(
                        step="node_exit",
                        node=node_name,
                        agent=agent.name,
                        direction="out",
                        data={
                            "council_response": response_text,
                            "modifier_side_effects": side_effects,
                        },
                    )
                )

            trait_entries = list(pipeline_result.trait_log)
            if response_text is not None:
                trait_entries.append({
                    "trait": agent.trait_name,
                    "decision": "responded",
                    "reason": f"Response length: {len(response_text)} chars",
                    "timestamp": logs[-1]["timestamp"] if logs else "",
                })
            elif not trait_entries:
                trait_entries.append({
                    "trait": agent.trait_name,
                    "decision": "agent-error",
                    "reason": "Pipeline returned no response",
                    "timestamp": logs[-1]["timestamp"] if logs else "",
                })

            return {
                "council_responses": {agent.trait_name: response_text},
                "interaction_log": logs,
                "trait_log": trait_entries,
            }

        return node

    async def _synthesize_node(
        self, state: dict, config: RunnableConfig | None = None
    ) -> dict:
        node_name = "synthesize"
        logs: list[dict] = []
        council_responses = state.get("council_responses") or {}
        question = _extract_question(state)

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

        user_prompt = (
            f"The council has been asked:\n\n> {question}\n\nCouncil responses:\n\n{context}"
        )

        logs.append(
            log_entry(
                step="node_enter",
                node=node_name,
                agent="Prism",
                direction="in",
                data={
                    "state_in": {
                        "question": question,
                        "council_responses": council_responses,
                        "absent_voices": absent_voices,
                    },
                },
            )
        )

        logs.append(
            log_entry(
                step="llm_request",
                node=node_name,
                agent="Prism",
                direction="out",
                data={
                    "model": self.model_name,
                    "messages": [
                        {"role": "system", "content": SYNTHESIS_SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
        )

        llm = ChatAnthropic(model=self.model_name)
        try:
            response = await llm.ainvoke([
                SystemMessage(content=SYNTHESIS_SYSTEM_PROMPT),
                HumanMessage(content=user_prompt),
            ])
            synthesis = response.content
        except Exception as exc:
            logger.error("Prism synthesis failed: %s", exc, exc_info=True)
            synthesis = (
                "Synthesis unavailable due to an error. "
                "Review individual agent responses in council_responses."
            )
            logs.append(
                log_entry(
                    step="node_error",
                    node=node_name,
                    agent="Prism",
                    direction="out",
                    data={"error": str(exc)},
                )
            )

        if "node_error" not in {e["step"] for e in logs}:
            logs.append(
                log_entry(
                    step="llm_response",
                    node=node_name,
                    agent="Prism",
                    direction="in",
                    data={"content": synthesis},
                )
            )

        logs.append(
            log_entry(
                step="council_complete",
                node=node_name,
                agent="Prism",
                direction="out",
                data={"synthesis": synthesis},
            )
        )

        return {
            "synthesis": synthesis,
            "interaction_log": logs,
        }
