# AGENTS.md — Psyche: Multi-Agent Personality Framework

> This file is the canonical instruction set for any AI coding agent (Cursor, Claude Code,
> GitHub Copilot, Windsurf, Aider) working on this project. Read this fully before writing
> any code. Rules here override general best practices.

---

## 1. Project Overview

**Psyche** is an experimental open source framework where AI agents carry psychological
trait profiles — fear, courage, honesty, creativity, confidence — that actively modify
their decision-making logic at runtime, not just their tone.

This is NOT a chatbot personality project. Traits are implemented as **LangGraph node
interceptors** that change how an agent reasons, what tools it calls, and when it refuses
to act.

### Repo structure

```
psyche/
├── packages/
│   ├── core/               # Python trait framework (pip installable)
│   │   ├── psyche/
│   │   │   ├── traits.py       # Trait definitions + intensity scale
│   │   │   ├── modifiers.py    # LangGraph node interceptors per trait
│   │   │   ├── profile.py      # AgentProfile class
│   │   │   └── council.py      # Multi-agent council orchestration
│   │   ├── tests/
│   │   └── pyproject.toml
│   ├── api/                # FastAPI server — bridges Council to HTTP
│   │   ├── server.py           # POST /api/council endpoint
│   │   └── pyproject.toml
│   ├── playground/         # React + Vite visual demo (ships in repo)
│   │   ├── src/
│   │   │   ├── components/
│   │   │   ├── agents/         # Agent response config per scenario
│   │   │   └── App.tsx
│   │   └── package.json
│   └── examples/           # Runnable example scripts
│       ├── aws_decision.py
│       ├── startup_pivot.py
│       └── code_review.py
├── docs/
├── AGENTS.md               # This file
├── README.md
└── pyproject.toml          # Root workspace config
```

---

## 2. Core Concepts — Read Before Coding

### 2.1 What a Trait Is

A trait is a named intensity value between 0.0 and 1.0 that intercepts the agent graph
at specific decision points. It is NOT a system prompt modifier.

```python
@dataclass
class Trait:
    name: str           # "fear", "courage", "honesty", "creativity", "confidence"
    intensity: float    # 0.0 = dormant, 1.0 = fully active
    triggers: list[str] # which node types this trait intercepts
```

### 2.2 How Traits Hook Into LangGraph

Every trait registers one or more **node wrappers**. When the graph executes a node,
registered wrappers run before/after the node function:

- `fear` wraps any tool node that has `irreversible=True` in metadata
- `honesty` wraps the final response node — checks if response fills knowledge gaps
- `courage` wraps uncertainty-detection — decides to proceed or escalate
- `creativity` wraps the planning node — forces multi-path exploration above threshold
- `confidence` wraps the output formatter — adjusts hedging language

Never implement traits as prompt injections. Traits must affect graph structure or
routing decisions.

### 2.3 The Council Pattern

A Council is a LangGraph supervisor graph where each worker node is an agent with a
distinct trait profile. The supervisor routes the question to all workers in parallel,
collects responses, and passes them to a Synthesizer agent that produces a final verdict.

```
User Input → Supervisor → [Fear, Courage, Honesty, Creativity, Confidence] → Synthesizer → Output
```

### 2.4 Agent Identities

| Trait       | Agent Name | Symbol | Color hex | Bio                                                                 |
|-------------|------------|--------|-----------|---------------------------------------------------------------------|
| Fear        | Veil       | VEI    | #e05a5a   | What fear pulls over perception — turns possibilities into threats. |
| Courage     | Spark      | SPA    | #f4a23a   | The moment before action ignites — small but necessary.             |
| Honesty     | Mirror     | MIR    | #4fc3a1   | Shows what is, not what you want to see. No distortion.             |
| Creativity  | Drift      | DRI    | #b06ef3   | Willingness to leave the known path and see where it leads.         |
| Confidence  | Anchor     | ANC    | #5ba8f5   | Holds position under pressure — certainty that doesn't drift.       |
| Synthesizer | Prism      | PRI    | #f0e060   | Takes all the distinct colors in and produces a single unified spectrum. |

These names and colors are canonical. Do not rename or recolor without updating
ALL references: core/, playground/, docs/, and README.

---

## 3. Coding Rules for AI Agents

### 3.1 Language & Stack

- **Core framework**: Python 3.11+, LangGraph 0.2+, LangChain core
- **LLM**: Claude (claude-sonnet-4-5 default), configurable via env
- **Playground**: React 18, TypeScript, Vite, Tailwind CSS
- **Package manager**: `uv` for Python, `pnpm` for Node
- **Testing**: pytest for Python, vitest for TypeScript
- **No ORM** — if persistence is needed, use Supabase client directly

### 3.2 File Modification Rules

- Never modify `packages/core/psyche/traits.py` trait names or the intensity scale
  without updating ALL agent files that reference those trait names
- Never modify agent identity names/colors without updating the canonical table in
  this file AND in `packages/playground/src/agents/config.ts`
- `AGENTS.md` (this file) is the source of truth — if code contradicts it, fix the code
- Every new trait interceptor MUST have a corresponding pytest test in `tests/`

### 3.3 How to Implement a New Trait

Follow this exact pattern — do not deviate:

```python
# packages/core/psyche/modifiers.py

from functools import wraps
from .traits import Trait, TraitProfile

def apply_fear_modifier(node_fn, trait: Trait):
    """
    Wraps a tool node. If trait.intensity > 0.6, runs a risk assessment
    subgraph before allowing the tool call to proceed.
    High fear (>0.8): requires explicit confirmation for irreversible actions.
    Medium fear (0.6-0.8): adds a warning to the state, proceeds.
    Low fear (<0.6): passthrough, no modification.
    """
    @wraps(node_fn)
    async def wrapper(state: dict, config: dict):
        if trait.intensity > 0.6 and state.get("tool_metadata", {}).get("irreversible"):
            risk = await assess_risk(state, trait.intensity)
            if risk.score > 0.8 and trait.intensity > 0.8:
                return {**state, "blocked": True, "block_reason": risk.reason}
            state = {**state, "risk_warning": risk.reason}
        return await node_fn(state, config)
    return wrapper
```

Pattern rules:
- Wrapper functions must be `async`
- State is always immutable — return a new dict, never mutate
- Every modifier must log its decision to `state["trait_log"]` list
- Intensity thresholds: low < 0.4, medium 0.4–0.7, high > 0.7

### 3.4 State Schema

All agents share this base state. Extend it, never replace it:

```python
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages

class PsycheState(TypedDict):
    messages: Annotated[list, add_messages]
    trait_profile: dict          # {trait_name: intensity}
    trait_log: list[dict]        # [{trait, decision, reason, timestamp}]
    tool_metadata: dict          # {irreversible: bool, scope: str}
    risk_warning: str | None     # set by fear modifier
    blocked: bool                # set when fear blocks execution
    block_reason: str | None
    council_responses: dict      # {agent_name: response_text}
    synthesis: str | None        # Prism final verdict
```

### 3.5 Environment Variables

Required in `.env` (never hardcode):

```
ANTHROPIC_API_KEY=         # required
LANGGRAPH_API_URL=         # optional, for LangGraph Cloud
SUPABASE_URL=              # optional, for persistence
SUPABASE_ANON_KEY=         # optional
PSYCHE_DEFAULT_MODEL=claude-sonnet-4-5  # override model
PSYCHE_LOG_LEVEL=INFO
```

Never commit `.env`. Always reference `.env.example` in docs.

### 3.6 Error Handling Rules

- Trait modifiers must NEVER raise exceptions that kill the graph. Catch, log to
  `trait_log`, and degrade gracefully (passthrough behavior)
- If an agent in a council fails, the council continues with remaining agents —
  the Synthesizer notes the absent voice
- API errors: retry once with exponential backoff, then fail with structured error state

### 3.7 Testing Requirements

Every PR must include:

```python
# tests/test_fear_modifier.py — example pattern to follow

import pytest
from psyche.traits import Trait
from psyche.modifiers import apply_fear_modifier

@pytest.mark.asyncio
async def test_high_fear_blocks_irreversible_action():
    trait = Trait(name="fear", intensity=0.9, triggers=["tool"])
    state = {
        "messages": [],
        "tool_metadata": {"irreversible": True},
        "trait_log": [],
    }
    async def mock_node(state, config): return state
    wrapped = apply_fear_modifier(mock_node, trait)
    result = await wrapped(state, {})
    assert result["blocked"] is True

@pytest.mark.asyncio
async def test_low_fear_is_passthrough():
    trait = Trait(name="fear", intensity=0.2, triggers=["tool"])
    state = {"messages": [], "tool_metadata": {"irreversible": True}, "trait_log": []}
    async def mock_node(state, config): return {**state, "executed": True}
    wrapped = apply_fear_modifier(mock_node, trait)
    result = await wrapped(state, {})
    assert result.get("executed") is True
    assert result.get("blocked") is not True
```

---

## 4. Playground Rules

The playground (`packages/playground/`) is the visual demo. It is the first thing people
see on GitHub. It must always work and look good.

### 4.1 Playground Tech Decisions

- React 18 + TypeScript — no exceptions
- Tailwind CSS for styling — no inline style objects except for dynamic agent colors
- Agent colors are defined ONLY in `src/agents/config.ts` — never hardcode hex values
  in component files
- Animations: CSS keyframes only — no Framer Motion, no GSAP (keep bundle small)
- The playground uses **mock responses** by default (no API key needed to demo)
- A `VITE_USE_LIVE_API=true` env flag switches to real LangGraph calls

### 4.2 Component Structure

```
src/
├── components/
│   ├── Council.tsx          # Main arena — renders all agent messages
│   ├── AgentBubble.tsx      # Single agent message with typing animation
│   ├── AgentRoster.tsx      # Left sidebar agent list
│   ├── ScenarioSelector.tsx # Scenario picker
│   ├── SynthesisPanel.tsx   # Prism verdict at bottom
│   └── StatusPill.tsx       # Running / idle / complete indicator
├── agents/
│   ├── config.ts            # Canonical agent names, colors, traits
│   └── scenarios.ts         # All scenario definitions + mock responses
├── hooks/
│   └── useCouncil.ts        # Council orchestration logic
└── App.tsx
```

### 4.3 Adding a New Scenario

Add to `packages/playground/src/agents/scenarios.ts`:

```typescript
export const scenarios: Scenario[] = [
  {
    id: "your_scenario_id",
    label: "CATEGORY LABEL",      // uppercase, max 2 words
    title: "The decision question in plain language.",
    responses: {
      fear:       "Veil's response...",
      courage:    "Spark's response...",
      honesty:    "Mirror's response...",
      creativity: "Drift's response...",
      confidence: "Anchor's response...",
    },
    synthesis: "Prism's synthesized verdict...",
  },
]
```

Scenario writing rules:
- Each response must be 2–4 sentences, written from the trait's perspective
- Fear responses must identify specific risks and name them
- Honesty responses must identify what information is missing — never fake certainty
- Creativity responses must propose an unexpected third option
- Courage and Confidence sound similar but differ: Courage acknowledges risk and
  proceeds anyway; Confidence doesn't acknowledge doubt
- Synthesis must reference at least 3 agents by name and give a concrete recommendation

---

## 5. Git & PR Workflow

### Branch naming

```
feat/trait-{name}         # new trait implementation
feat/scenario-{name}      # new playground scenario
fix/modifier-{trait}      # bug in specific modifier
docs/update-{section}     # documentation only
```

### Commit format (conventional commits)

```
feat(core): add creativity modifier with multi-path planning
fix(playground): fix typing animation timing on fast responses
docs(agents): add AWS deployment scenario
test(fear): add edge case for intensity=0.5 threshold
```

### PR checklist (agent must verify before marking complete)

- [ ] All new traits have tests in `tests/`
- [ ] `packages/playground/src/agents/config.ts` is consistent with `AGENTS.md` table
- [ ] `.env.example` updated if new env vars added
- [ ] `README.md` updated if public API changed
- [ ] Playground still works with `pnpm dev` in `packages/playground/`
- [ ] `pytest packages/core/tests/` passes with no failures
- [ ] No hardcoded API keys, no `.env` committed

---

## 6. What NOT To Do

These are the most common mistakes — AI agents must avoid them:

**Never** implement traits as system prompt modifications:
```python
# WRONG
system_prompt = f"You are a {trait.name} agent. Be very {trait.name}."

# RIGHT
# Traits modify graph structure and routing, not prompts
graph.add_node("tool_call", apply_fear_modifier(tool_node, fear_trait))
```

**Never** mutate state in place:
```python
# WRONG
state["blocked"] = True
return state

# RIGHT
return {**state, "blocked": True}
```

**Never** hardcode agent colors in component files:
```tsx
// WRONG
<div style={{ color: "#e05a5a" }}>Veil</div>

// RIGHT
import { AGENTS } from "../agents/config";
<div style={{ color: AGENTS.fear.color }}>Veil</div>
```

**Never** let a council agent failure stop the council:
```python
# WRONG
responses[agent.name] = await agent.run(question)  # unhandled exception kills council

# RIGHT
try:
    responses[agent.name] = await agent.run(question)
except Exception as e:
    responses[agent.name] = None
    state["trait_log"].append({"agent": agent.name, "error": str(e)})
```

**Never** add a new scenario without responses for ALL 5 agents + synthesis.

---

## 7. Running the Project

### Setup

```bash
# Clone
git clone https://github.com/your-handle/psyche
cd psyche

# Python core
pip install uv
uv sync
cp packages/core/.env.example packages/core/.env
# Add your ANTHROPIC_API_KEY to .env

# Playground
cd packages/playground
pnpm install
pnpm dev         # opens at localhost:5173
```

### Run tests

```bash
# From repo root
pytest packages/core/tests/ -v

# Single trait
pytest packages/core/tests/test_fear_modifier.py -v
```

### Run a council example

```bash
cd packages/core
python -m psyche.examples.aws_decision
```

---

## 8. Roadmap Context (for agents making architectural decisions)

Phases planned — do not implement phase 2+ unless explicitly asked:

**Phase 1 (current):** Core trait framework + playground demo + 4 scenarios. Python only.
TypeScript SDK is NOT in scope yet.

**Phase 2:** Live API mode in playground (real LangGraph calls, streaming responses).
Supabase persistence for council run history.

**Phase 3:** `pip install psyche-agents` published to PyPI. npm package for TypeScript.
AWS Bedrock integration as an example.

**Phase 4:** Trait intensity tuning UI in playground. User-configurable trait profiles.
Community scenario submissions.

When in doubt about scope: do the simplest thing that works for Phase 1.

---

## 9. Questions an Agent Should Ask Before Starting

Before writing any code, an AI coding agent should verify:

1. Which package am I working in — `core`, `playground`, or `examples`?
2. Am I modifying an existing trait or adding a new one?
3. Does this change affect the canonical agent table in Section 2.4?
4. Do I need to update `scenarios.ts` to match?
5. What tests will prove this works?
6. Does this belong in Phase 1 or is it Phase 2+ scope?

If any answer is unclear, add a `TODO:` comment and flag it — do not guess.
