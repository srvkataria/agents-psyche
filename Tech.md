# Psyche — Technical Architecture

> How LangGraph is used in this codebase, what data passes between nodes/agents/LLM, and how the trace UI works.
>
> **Maintenance:** Update this file whenever architecture changes — graph structure, nodes, state schema, API contracts, or request flow. See `AGENTS.md` §3.2.

---

## 1. LangGraph topology — 6 independent nodes

| LangGraph node | Agent | Role |
|----------------|-------|------|
| `agent_fear` | Veil | Independent worker — fear trait |
| `agent_courage` | Spark | Independent worker — courage trait |
| `agent_honesty` | Mirror | Independent worker — honesty trait |
| `agent_creativity` | Drift | Independent worker — creativity trait |
| `agent_confidence` | Anchor | Independent worker — confidence trait |
| `synthesize` | Prism | Reads all council responses, produces verdict |

**Fan-out / fan-in:** LangGraph `Send` dispatches from `START` to all five agent nodes **in parallel**. Each agent node has an edge to `synthesize`. LangGraph waits for all five to finish before running `synthesize`.

```python
graph.add_conditional_edges(START, self._fan_out_to_agents, [...])
for agent in self.agents:
    graph.add_edge(f"agent_{agent.trait_name}", "synthesize")
graph.add_edge("synthesize", END)
```

### Execution flow

```mermaid
flowchart TB
    START([START]) --> FO{fan-out Send}
    FO --> AF[agent_fear]
    FO --> AC[agent_courage]
    FO --> AH[agent_honesty]
    FO --> AD[agent_creativity]
    FO --> AN[agent_confidence]
    AF --> SYN[synthesize]
    AC --> SYN
    AH --> SYN
    AD --> SYN
    AN --> SYN
    SYN --> END([END])
```

Trait **subgraph pipelines** run inside each agent node (`agent_subgraphs.py`). The standalone **modifiers** in `modifiers.py` remain available for tool-node graphs outside the council.

---

## 1b. Option B — shared prompt + per-trait subgraphs

All five council agents use **one identical system prompt** (`SHARED_COUNCIL_SYSTEM_PROMPT` in `agent_subgraphs.py`). Trait personality is **not** role-play text — it comes from graph pipelines that produce structured **analysis context** passed into the final council LLM call.

| Trait | Agent | Subgraph pipeline |
|-------|-------|-------------------|
| fear | Veil | Infer risk from question → `assess_risk` → may **block** → LLM risk analysis → shared council call |
| courage | Spark | Uncertainty detection → may **escalate** (no LLM) → LLM proceed analysis → shared council call |
| honesty | Mirror | LLM gap audit → shared council call → gap rewrite subgraph if needed |
| creativity | Drift | 1–2 parallel planning-path LLM calls → optional merge → shared council call |
| confidence | Anchor | Shared council call → assertive rewrite or tentative prefix based on intensity |

Each `llm_request` trace entry includes a `subgraph` field (e.g. `fear_risk_analysis`, `shared_council`, `creativity_path_a`).

**Typical LLM calls per agent:** 2–4 (subgraph task calls + one shared council call + optional post-process).

---

## 2. What data passes between components

Every hand-off is recorded in `state["interaction_log"]` and returned to the playground.

### 2.1 Council start (graph entry)

| From | To | Data |
|------|-----|------|
| User / API | `Council.run()` | `question: string` |
| `Council.run()` | Initial state | `messages: [HumanMessage(question)]`, `trait_profile: {fear: 0.9, ...}` |
| `Council.run()` | `interaction_log` | `council_start` entry: question, trait_profile, model, agent list |

### 2.2 Each agent node (`agent_<trait>`)

Each of the five nodes runs a **trait-specific subgraph pipeline** (`run_agent_pipeline` in `agent_subgraphs.py`):

```mermaid
sequenceDiagram
    participant LG as LangGraph
    participant N as agent node
    participant SG as trait subgraph
    participant LLM as Claude

    LG->>N: Send payload (question, trait_profile, tool_metadata)
    N->>N: log node_enter
    N->>SG: run trait pipeline
    SG->>SG: subgraph steps (risk, paths, gap audit, etc.)
    SG->>LLM: task-specific LLM calls (subgraph field in trace)
    alt blocked or escalated
        SG-->>N: graph-only response (no shared council call)
    else proceed
        SG->>LLM: shared council call (SHARED_COUNCIL_SYSTEM_PROMPT + analysis context)
        LLM-->>SG: response
        SG->>LLM: optional post-process (gap rewrite, assertive rewrite)
    end
    SG-->>N: response, trait_log, interaction_log entries
    N->>N: log modifier, node_exit
    N-->>LG: council_responses[trait], interaction_log[], trait_log[]
```

**Fan-out note:** LangGraph `Send` branches do not inherit the full graph state. Each `Send` payload must include `council_question`, `trait_profile`, and `tool_metadata` explicitly (see `_fan_out_payload` in `council.py`).

#### Input to each agent node (via Send payload + merge)

```json
{
  "council_question": "<user question>",
  "trait_profile": {"fear": 0.9, "courage": 0.15, ...},
  "tool_metadata": {}
}
```

Agents do **not** receive other agents' responses — they only see the original question and shared state metadata.

#### Shared council LLM call (logged as `llm_request`, `subgraph: "shared_council"`)

| Field | Value |
|-------|-------|
| `model` | `PSYCHE_DEFAULT_MODEL` (default `claude-sonnet-4-5`) |
| `messages[0].role` | `system` — **same for all agents**: `SHARED_COUNCIL_SYSTEM_PROMPT` |
| `messages[1].role` | `user` — question + structured analysis context from the trait subgraph |

The user message is built by `_build_council_user_message()` — it includes the advisor pipeline name and JSON analysis context produced by graph steps, **not** a trait identity prompt.

#### Subgraph task LLM calls (logged as `llm_request` with `subgraph` field)

| Trait | Subgraph steps | May skip shared council call |
|-------|----------------|------------------------------|
| fear | `fear_risk_analysis` | Yes — if blocked (`risk > 0.8`, irreversible, intensity > 0.8) |
| courage | `courage_proceed_analysis` | Yes — if escalated (uncertainty + low courage) |
| honesty | `honesty_gap_audit`, optional `honesty_gap_rewrite` | No |
| creativity | `creativity_path_a/b`, optional `creativity_merge` | No |
| confidence | optional `confidence_assertive_rewrite` | No |

#### Trait decisions (logged as `modifier`)

Pipeline steps append to `trait_log` via `log_trait_decision()` — same decisions as the standalone modifiers (`blocked`, `escalate`, `multi-path`, etc.), duplicated into `interaction_log`.

#### Output from each agent node (merged via reducers)

```json
{
  "council_responses": {"fear": "<Veil's response text>"},
  "interaction_log": ["node_enter", "subgraph", "llm_request*", "modifier*", "node_exit"],
  "trait_log": [{"trait": "fear", "decision": "responded", ...}]
}
```

Parallel nodes merge `council_responses` (dict merge), `interaction_log` (list append), and `trait_log` (list append).

### 2.3 Synthesis node (`synthesize` / Prism)

#### Input (after all five agents complete)

| Field | Content |
|-------|---------|
| `council_responses` | All five agent response strings keyed by trait |
| `messages` | Original question |

Prism does **not** call agents again — it only reads their stored responses.

#### LLM request (logged as `llm_request`)

| Message | Content |
|---------|---------|
| **System** | `SYNTHESIS_SYSTEM_PROMPT` — synthesize tensions, reference ≥3 agents by name, give actionable verdict |
| **User** | Formatted block: original question + markdown summaries of each agent response |

Example user prompt shape:

```markdown
The council has been asked:

> Should we hire this candidate?

Council responses:

**Veil (fear):** ...

**Spark (courage):** ...
```

#### Output

```json
{
  "synthesis": "<Prism verdict>",
  "interaction_log": ["node_enter", "llm_request", "llm_response", "council_complete"]
}
```

---

## 3. Interaction log schema

**File:** `packages/core/psyche/interaction_log.py`

Each entry:

```json
{
  "timestamp": "2026-06-25T12:00:00.000+00:00",
  "step": "llm_request",
  "node": "agent_fear",
  "agent": "Veil",
  "direction": "out",
  "data": { }
}
```

| `step` | Meaning |
|--------|---------|
| `council_start` | Run initialized with question and trait profile |
| `node_enter` | Graph node received state (`state_in` snapshot) |
| `subgraph` | Non-LLM pipeline phase (risk scan, uncertainty detection, blocked) |
| `llm_request` | Full prompts sent to Claude (`messages` array, includes `subgraph` key) |
| `llm_response` | Raw text returned from Claude |
| `modifier` | Trait interceptor decision (from `trait_log`) |
| `node_exit` | Node output (`council_response` or modifier side effects) |
| `node_error` | Agent or synthesis failure |
| `council_complete` | Final synthesis written |

**Typical event count per run:** ~1 council_start + (8–15 events × 5 agents) + ~4 synthesis events ≈ **45–80 entries** (more LLM calls than the previous per-trait prompt design).

---

## 4. Shared state: `PsycheState`

**File:** `packages/core/psyche/state.py`

| Field | Reducer | Purpose |
|-------|---------|---------|
| `messages` | `add_messages` | User question |
| `trait_profile` | last value | Trait intensities at run start |
| `council_question` | last value | User question (required for parallel `Send` branches) |
| `trait_log` | list append | Modifier audit trail |
| `interaction_log` | list append | Full trace for UI |
| `council_responses` | dict merge | One key per agent, merged in parallel |
| `synthesis` | last value | Prism verdict |
| `tool_metadata`, `blocked`, `escalate`, etc. | last value | Modifier side effects |

---

## 5. API contract

**`POST /api/council`**

Request:
```json
{ "question": "...", "model": "claude-sonnet-4-5" }
```

Response:
```json
{
  "question": "...",
  "agents": [{ "trait": "fear", "name": "Veil", "symbol": "VEI", "response": "..." }],
  "synthesis": "...",
  "trait_log": [...],
  "interaction_log": [...]
}
```

---

## 6. Playground trace UI

**File:** `packages/playground/src/components/InteractionLogPanel.tsx`

- Appears after council completes
- Collapsible timeline of all `interaction_log` entries
- Expand any event to see:
  - **LLM requests** — full system + user prompts
  - **LLM responses** — raw model output
  - **Node enter** — state snapshot JSON
  - **Modifiers** — decision/reason JSON

Color-coded by agent (matches `config.ts` colors).

---

## 7. LLM call budget

| Step | Calls |
|------|-------|
| 5 agent subgraph pipelines | ~2–4 × Claude each (parallel), trait-dependent |
| 1 synthesize node | 1 × Claude |
| **Total** | **~11–21 LLM calls per council run** (Option B subgraph architecture) |

Agents do not share context with each other — only Prism sees all five responses.

---

## 8. Key files

| File | Role |
|------|------|
| `packages/core/psyche/council.py` | 6-node LangGraph, fan-out, synthesis |
| `packages/core/psyche/agent_subgraphs.py` | Shared prompt + per-trait subgraph pipelines |
| `packages/core/psyche/interaction_log.py` | Trace entry helpers |
| `packages/core/psyche/state.py` | State schema + parallel reducers |
| `packages/core/psyche/modifiers.py` | Trait interceptors (standalone tool graphs + helpers for subgraphs) |
| `packages/api/server.py` | Returns `interaction_log` to client |
| `packages/playground/src/components/InteractionLogPanel.tsx` | Trace UI |

---

## 9. Summary

Psyche uses **6 LangGraph nodes**: five **independent parallel agent nodes** (one per trait) and one **synthesis node**. Data flow is strictly:

1. Question → all five agents in parallel (each: state in → modifier → LLM → response out)
2. All five responses → Prism → synthesis

Every prompt, state snapshot, modifier decision, and LLM response is captured in `interaction_log` and shown in the playground **Interaction trace** panel.
