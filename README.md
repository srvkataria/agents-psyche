# Psyche — Multi-Agent Personality Framework

> AI agents with psychological trait profiles that actively modify their decision-making logic at runtime.

Psyche is an experimental open-source framework where agents carry personality traits — **fear, courage, honesty, creativity, confidence** — implemented as **LangGraph node interceptors** that change how an agent reasons, what tools it calls, and when it refuses to act.

This is **not** a chatbot personality project. Traits affect graph structure and routing decisions, not system prompts.

---

## The Council

A Council is a LangGraph supervisor graph where each worker node is an agent with a distinct trait profile. All agents run in parallel, and **Logos** (the Synthesizer) produces a final verdict.

```
User Input → Supervisor → [Nyx, Ares, Aletheia, Muse, Kratos] → Logos → Output
```

| Agent    | Trait       | Symbol | Focus                                  |
|----------|-------------|--------|----------------------------------------|
| Nyx      | Fear        | NYX    | Risk identification, irreversible acts |
| Ares     | Courage     | ARE    | Overcoming uncertainty, bold action    |
| Aletheia | Honesty     | ALE    | Knowledge gaps, epistemic integrity    |
| Muse     | Creativity  | MUS    | Third options, unexpected paths        |
| Kratos   | Confidence  | KRA    | Assertive output, conviction           |
| Logos    | Synthesizer | LOG    | Integrates all voices, final verdict   |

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

## Roadmap

- **Phase 1 (current):** Core trait framework + playground demo + 4 scenarios
- **Phase 2:** Live API mode, streaming responses, Supabase run history
- **Phase 3:** `pip install psyche-agents`, npm package, AWS Bedrock example
- **Phase 4:** Trait intensity tuning UI, user-configurable profiles

---

## License

MIT
