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

## Traits & Values

Each agent carries a full trait profile — five intensity values between 0.0 and 1.0 that determine how it reasons. One trait is dominant (the agent's primary perspective), but secondary traits create realistic personality co-variance.

| Agent  | Fear | Courage | Honesty | Creativity | Confidence | Role |
|--------|------|---------|---------|------------|------------|------|
| Veil   | **0.90** | 0.15 | 0.65 | 0.30 | 0.20 | Risk-first analysis |
| Spark  | 0.10 | **0.90** | 0.50 | 0.60 | 0.85 | Action under uncertainty |
| Mirror | 0.40 | 0.50 | **0.95** | 0.45 | 0.50 | Epistemic integrity |
| Drift  | 0.20 | 0.70 | 0.60 | **0.95** | 0.70 | Third-option exploration |
| Anchor | 0.10 | 0.80 | 0.50 | 0.40 | **0.95** | Decisive conviction |
| Prism  | — | — | — | — | — | Synthesizes all voices into a final verdict |

Intensity thresholds:
- **Low** (< 0.4) — dormant, passthrough
- **Medium** (0.4–0.7) — active but permissive
- **High** (> 0.7) — fully engaged, may block or reroute

High fear paired with low confidence (Veil) produces cautious, risk-averse reasoning. High courage paired with high confidence (Spark, Anchor) produces bold, decisive output. These profiles are not cosmetic — they drive which LangGraph node interceptors fire and how aggressively they modify the decision path.

---

## Use Cases

Psyche councils are designed for high-stakes decisions where a single perspective is dangerous. Ten areas where multi-trait deliberation changes the outcome:

| # | Domain | Example Decision | Why a Council Helps |
|---|--------|-----------------|---------------------|
| 1 | **Production Incidents** | Deploy an unverified hotfix at 2 AM? | Veil flags cascading failure risk, Drift proposes canary releases, Mirror catches missing root-cause analysis |
| 2 | **Startup Strategy** | Pivot the product with limited runway? | Spark pushes past sunk-cost paralysis, Veil quantifies burn-rate risk, Mirror demands a diagnosis before action |
| 3 | **Hiring Decisions** | Hire a brilliant engineer with a conflict history? | Anchor backs conviction on talent, Veil models team-fragmentation cost, Drift designs a pod structure to contain risk |
| 4 | **Code Review & Merges** | Ship a critical fix with incomplete test coverage? | Mirror identifies which untested paths carry real risk, Drift suggests feature-flag shadow testing, Spark weighs user impact of delay |
| 5 | **Investment & Funding** | Accept a term sheet with aggressive liquidation preferences? | Veil models downside scenarios, Anchor holds conviction on valuation, Mirror surfaces what the cap table actually says |
| 6 | **Product Launches** | Launch with known UX issues to hit a market window? | Spark argues for first-mover advantage, Veil names the retention risk, Drift proposes a soft launch to a subset |
| 7 | **Security Response** | Disclose a vulnerability before a patch is ready? | Mirror demands epistemic honesty with users, Veil assesses exploit-in-the-wild probability, Anchor drives a decisive timeline |
| 8 | **M&A Due Diligence** | Acquire a competitor with strong tech but cultural mismatch? | Veil flags integration failure patterns, Drift reframes as acqui-hire structure, Mirror identifies what due diligence is actually missing |
| 9 | **Infrastructure Migration** | Migrate to a new cloud provider mid-quarter? | Veil maps rollback complexity, Spark argues the cost of another quarter on legacy, Drift proposes a dual-run transition |
| 10 | **AI & Ethics Review** | Deploy an AI feature that improves metrics but raises bias concerns? | Mirror refuses to ignore the bias data, Veil models regulatory and reputational exposure, Drift designs an A/B framework that measures fairness alongside performance |

Each scenario benefits from agents that disagree by design — not because they are wrong, but because they see different dimensions of the same problem.

---

## Architecture

How a Council deliberation flows through the LangGraph supervisor graph:

```mermaid
flowchart TB
    Input["🎯 User Input"]
    Supervisor["Supervisor Node"]

    subgraph Council["Council — Parallel Deliberation"]
        direction LR
        Veil["🔴 Veil\nFear · 0.90\n─────────\nTool node\ninterceptor"]
        Spark["🟠 Spark\nCourage · 0.90\n─────────\nUncertainty\ndetection"]
        Mirror["🟢 Mirror\nHonesty · 0.95\n─────────\nResponse\nvalidation"]
        Drift["🟣 Drift\nCreativity · 0.95\n─────────\nPlanning node\nexpansion"]
        Anchor["🔵 Anchor\nConfidence · 0.95\n─────────\nOutput\nformatter"]
    end

    Prism["🟡 Prism — Synthesizer\nIntegrates all voices → Final Verdict"]
    Output["📋 Council Output"]

    Input --> Supervisor
    Supervisor --> Veil & Spark & Mirror & Drift & Anchor
    Veil & Spark & Mirror & Drift & Anchor --> Prism
    Prism --> Output

    style Input fill:#1a1a2e,stroke:#f0e060,color:#f0f0f0
    style Supervisor fill:#1a1a2e,stroke:#888,color:#f0f0f0
    style Council fill:#111122,stroke:#444,color:#f0f0f0
    style Veil fill:#1a1a2e,stroke:#e05a5a,color:#e05a5a
    style Spark fill:#1a1a2e,stroke:#f4a23a,color:#f4a23a
    style Mirror fill:#1a1a2e,stroke:#4fc3a1,color:#4fc3a1
    style Drift fill:#1a1a2e,stroke:#b06ef3,color:#b06ef3
    style Anchor fill:#1a1a2e,stroke:#5ba8f5,color:#5ba8f5
    style Prism fill:#1a1a2e,stroke:#f0e060,color:#f0e060
    style Output fill:#1a1a2e,stroke:#f0e060,color:#f0f0f0
```

Each trait intercepts at a different point in the graph — fear wraps tool calls, honesty wraps responses, creativity wraps planning nodes. They don't just "think differently"; they hook into different stages of the execution pipeline.

---

## Project Structure

```
psyche/
├── packages/
│   ├── core/               # Python trait framework (pip installable)
│   ├── api/                # FastAPI server — bridges Council to HTTP
│   ├── playground/         # React + Vite visual demo
│   └── examples/           # Runnable example scripts
├── .env.example            # Environment variable template
├── AGENTS.md               # Canonical instruction set for AI agents
├── README.md
└── pyproject.toml
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/srvkataria/agents-psyche.git
cd agents-psyche

# Python dependencies
pip install uv
uv sync

# Playground dependencies
cd packages/playground
pnpm install
cd ../..
```

### 2. Add your API key

```bash
cp .env.example .env
# Open .env and add your Anthropic API key:
# ANTHROPIC_API_KEY=sk-ant-...
```

### 3. Run in mock mode (no API key needed)

```bash
cd packages/playground
pnpm dev   # Opens at localhost:5173
```

The playground ships with 4 pre-built scenarios that run entirely on mock responses — no API key required. Great for exploring the UI and understanding how the council works.

### 4. Run in live mode (uses your Claude API key)

Start the API server and playground in two terminals:

```bash
# Terminal 1 — API server
cd packages/api
uvicorn server:app --reload --port 8000
```

```bash
# Terminal 2 — Playground with live mode enabled
cd packages/playground
echo "VITE_USE_LIVE_API=true" > .env
pnpm dev
```

In live mode, you can type any decision question and the council will deliberate using Claude in real-time. Each of the five agents calls Claude with its own system prompt and trait modifiers, then Prism synthesizes a final verdict.

### 5. Run a Python example directly

```bash
cd packages/core
python -m examples.aws_decision
# Also available: examples.startup_pivot, examples.code_review
```

---

## Running Tests

```bash
pytest packages/core/tests/ -v
```

---

## License

MIT
