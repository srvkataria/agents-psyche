# Psyche — Multi-Agent Personality Framework

> AI agents with psychological trait profiles that actively modify their decision-making logic at runtime.

Psyche is an experimental open-source framework where agents carry personality traits — **fear, courage, honesty, creativity, confidence** — implemented as **LangGraph node interceptors** that change how an agent reasons, what tools it calls, and when it refuses to act.

This is **not** a chatbot personality project. Traits affect graph structure and routing decisions, not system prompts.

---

## The Council

A Council is a LangGraph supervisor graph where each worker node is an agent with a distinct trait profile. All agents run in parallel, and **Prism** (the Synthesizer) produces a final verdict.

```
User Input → Supervisor → [Veil, Spark, Mirror, Drift, Anchor] → Prism → Output
```

| Agent  | Trait       | Symbol | Focus                                  |
|--------|-------------|--------|----------------------------------------|
| Veil   | Fear        | VEI    | Risk identification, irreversible acts |
| Spark  | Courage     | SPA    | Overcoming uncertainty, bold action    |
| Mirror | Honesty     | MIR    | Knowledge gaps, epistemic integrity    |
| Drift  | Creativity  | DRI    | Third options, unexpected paths        |
| Anchor | Confidence  | ANC    | Assertive output, conviction           |
| Prism  | Synthesizer | PRI    | Integrates all voices, final verdict   |

---

## Project Structure

```
psyche/
├── packages/
│   ├── core/               # Python trait framework (pip installable)
│   ├── playground/         # React + Vite visual demo
│   └── examples/           # Runnable example scripts
├── docs/
├── AGENTS.md               # Canonical instruction set for AI agents
├── README.md
└── pyproject.toml
```

---

## Quick Start

### Python Core

```bash
pip install uv
uv sync
cp .env.example packages/core/.env
# Add ANTHROPIC_API_KEY to .env
```

### Run a Council Example

```bash
cd packages/core
python -m examples.aws_decision
```

### Playground (Visual Demo)

```bash
cd packages/playground
pnpm install
pnpm dev   # Opens at localhost:5173
```

No API key needed — the playground runs on mock responses by default.

---

## Core Concepts

### What a Trait Is

A trait is a named intensity value `[0.0, 1.0]` that intercepts the agent graph at specific decision points.

```python
@dataclass
class Trait:
    name: str        # "fear" | "courage" | "honesty" | "creativity" | "confidence"
    intensity: float  # 0.0 = dormant, 1.0 = fully active
    triggers: list[str]  # node types this trait intercepts
```

### How Traits Hook Into LangGraph

Each trait registers async node wrappers that run before/after node functions:

- `fear` — wraps tool nodes flagged `irreversible=True`; blocks or warns based on risk score
- `honesty` — wraps response nodes; flags unacknowledged knowledge gaps
- `courage` — wraps uncertainty-detection; decides to proceed or escalate
- `creativity` — wraps planning nodes; forces multi-path exploration above threshold
- `confidence` — wraps output formatter; adjusts hedging language

### State Schema

```python
class PsycheState(TypedDict):
    messages: Annotated[list, add_messages]
    trait_profile: dict          # {trait_name: intensity}
    trait_log: list[dict]        # [{trait, decision, reason, timestamp}]
    tool_metadata: dict          # {irreversible: bool, scope: str}
    risk_warning: str | None
    blocked: bool
    block_reason: str | None
    council_responses: dict      # {agent_name: response_text}
    synthesis: str | None
```

---

## Running Tests

```bash
pytest packages/core/tests/ -v
```

---

## Traits & Values

Each agent carries a full trait profile — five intensity values between 0.0 and 1.0 that determine how it reasons. One trait is dominant (the agent's primary perspective), but secondary traits create realistic personality co-variance.

| Agent  | Fear | Courage | Honesty | Creativity | Confidence |
|--------|------|---------|---------|------------|------------|
| Veil   | **0.90** | 0.15 | 0.65 | 0.30 | 0.20 |
| Spark  | 0.10 | **0.90** | 0.50 | 0.60 | 0.85 |
| Mirror | 0.40 | 0.50 | **0.95** | 0.45 | 0.50 |
| Drift  | 0.20 | 0.70 | 0.60 | **0.95** | 0.70 |
| Anchor | 0.10 | 0.80 | 0.50 | 0.40 | **0.95** |

Intensity thresholds:
- **Low** (< 0.4) — dormant, passthrough
- **Medium** (0.4–0.7) — active but permissive
- **High** (> 0.7) — fully engaged, may block or reroute

High fear paired with low confidence (Veil) produces cautious, risk-averse reasoning. High courage paired with high confidence (Spark, Anchor) produces bold, decisive output. These profiles are not cosmetic — they drive which LangGraph node interceptors fire and how aggressively they modify the decision path.

---

## License

MIT
