# Psyche — Multi-Agent Personality Framework

> AI agents with psychological trait profiles that actively modify their decision-making logic at runtime.

Psyche is an experimental open-source framework where agents carry personality traits — **fear, courage, honesty, creativity, confidence** — implemented as **LangGraph pipelines and node interceptors** that change how an agent reasons, what tools it calls, and when it refuses to act.

This is **not** a chatbot personality project. In the council, all five agents share **one system prompt**; trait intensity drives **subgraph logic** (risk assessment, multi-path planning, gap analysis, blocking, escalation) — not role-play prompts.

---

## The Council

A Council is a LangGraph graph with **six nodes**: five parallel agent workers and one synthesizer. LangGraph `Send` fans out from `START` to all five agents at once; when they finish, **Prism** synthesizes a final verdict.

```
User Question → [Veil, Spark, Mirror, Drift, Anchor] (parallel) → Prism → Output
```

Each agent carries five trait intensities (0.0–1.0). The **bold** value is the dominant trait — the one that drives its subgraph pipeline. Secondary traits create realistic co-variance (e.g. Veil's high fear + low confidence = cautious risk-aversion).

| Agent | Focus | Fear | Courage | Honesty | Creativity | Confidence |
|-------|-------|:----:|:-------:|:-------:|:----------:|:----------:|
| **Veil** | Risk identification, irreversible acts | **0.90** | 0.15 | 0.65 | 0.30 | 0.20 |
| **Spark** | Action despite uncertainty, inaction cost | 0.10 | **0.90** | 0.50 | 0.60 | 0.85 |
| **Mirror** | Knowledge gaps, epistemic integrity | 0.40 | 0.50 | **0.95** | 0.45 | 0.50 |
| **Drift** | Third options, reframing constraints | 0.20 | 0.70 | 0.60 | **0.95** | 0.70 |
| **Anchor** | Decisive conviction, no equivocation | 0.10 | 0.80 | 0.50 | 0.40 | **0.95** |
| **Prism** | Synthesizes all voices into a final verdict | — | — | — | — | — |

> **Intensity thresholds:** Low (< 0.4) = dormant — Medium (0.4–0.7) = active but permissive — High (> 0.7) = fully engaged, may block or reroute.
>
> These profiles drive subgraph behavior — e.g. Veil may block on high-risk production decisions, Drift generates two planning paths at high creativity, Spark escalates to human when courage is low and the question is uncertain.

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

Each use case benefits from agents that disagree by design — not because they are wrong, but because they run different graph pipelines on the same question.

---

## Architecture

How a council deliberation flows through LangGraph (`packages/core/psyche/council.py`):

```mermaid
flowchart TB
    Input["User Question"]
    FO{"fan-out Send"}

    subgraph Agents["Five parallel agent nodes"]
        direction TB
        Veil["agent_fear · Veil<br/>Risk infer → assess_risk → may block<br/>→ risk analysis LLM → shared council call"]
        Spark["agent_courage · Spark<br/>Uncertainty detect → may escalate<br/>→ proceed analysis LLM → shared council call"]
        Mirror["agent_honesty · Mirror<br/>Gap audit LLM → shared council call<br/>→ optional gap rewrite"]
        Drift["agent_creativity · Drift<br/>1–2 planning-path LLMs → merge<br/>→ shared council call"]
        Anchor["agent_confidence · Anchor<br/>Shared council call<br/>→ assertive rewrite or tentative prefix"]
    end

    Prism["synthesize · Prism<br/>Reads all five responses → final verdict"]
    Output["Council output + interaction trace"]

    Input --> FO
    FO --> Veil & Spark & Mirror & Drift & Anchor
    Veil & Spark & Mirror & Drift & Anchor --> Prism
    Prism --> Output
```

**Key design points (see [Tech.md](./Tech.md) for full detail):**

- **Shared prompt:** All five agents use the same `SHARED_COUNCIL_SYSTEM_PROMPT`. Differentiation comes from **analysis context** produced by each trait's subgraph (`agent_subgraphs.py`), not identity role-play strings.
- **Parallel, independent:** Agents do not see each other's responses — only the original question and shared state metadata.
- **Subgraph pipelines:** Each `agent_*` node runs `run_agent_pipeline()` — typically 2–4 Claude calls per agent (task subgraphs + one shared council call + optional post-process).
- **LLM budget:** ~11–21 Claude calls per full council run (five agents + Prism synthesis).
- **Standalone modifiers:** `modifiers.py` exports reusable interceptors (fear on tool nodes, honesty on responses, etc.) for custom graphs outside the council. The council uses subgraph pipelines instead of wiring those modifiers directly.

---

## Interaction Trace

The playground includes an **Interaction trace** panel that shows every graph event returned in `interaction_log`:

- Subgraph phases (risk scan, blocked, uncertainty detection)
- Full LLM request/response pairs (including `subgraph` labels like `fear_risk_analysis`, `shared_council`)
- Trait decisions (`blocked`, `escalate`, `multi-path`, etc.)

The panel appears when a council run is active and updates when the API returns (~45–80 trace events per run).

---

## Example Deliberation

> **Illustrative output** for: *Hire a brilliant engineer who clashed at two previous companies?*  
> (The playground has no built-in scenarios — type any question and the council calls Claude live.)

```mermaid
flowchart TB
    Q["<b>HIRING</b><br/>Hire a brilliant engineer who<br/>clashed at two previous companies?"]

    Q --> V & S & M & D & A

    V["🔴 <b>Veil</b> · Fear 0.90<br/>─────────────────────────<br/>Two conflicts is a pattern, not a<br/>yellow flag. Risk: trust erosion,<br/>20–30% management overhead,<br/>and a departure that takes<br/>institutional knowledge with it."]

    S["🟠 <b>Spark</b> · Courage 0.90<br/>─────────────────────────<br/>Brilliant engineers who clash with<br/>mediocre teams look like culture<br/>problems. Don't conflate conflict<br/>with toxicity. Hire them, set<br/>expectations, manage actively."]

    M["🟢 <b>Mirror</b> · Honesty 0.95<br/>─────────────────────────<br/>Two data points, zero context.<br/>Personality clash? Ethical dispute?<br/>We need direct teammate<br/>references — not hiring managers.<br/>Pattern-matching ≠ signal."]

    D["🟣 <b>Drift</b> · Creativity 0.95<br/>─────────────────────────<br/>The question isn't whether to hire<br/>but in what structure. Small<br/>high-trust pod of 2–3 people,<br/>not a 12-person team. Design<br/>the role around the person."]

    A["🔵 <b>Anchor</b> · Confidence 0.95<br/>─────────────────────────<br/>Top talent is rare. Hire with a<br/>90-day expectations doc, pair<br/>with a strong team lead.<br/>Avoiding difficult hires<br/>produces mediocre teams."]

    V & S & M & D & A --> P

    P["🟡 <b>Prism</b> · Synthesis<br/>━━━━━━━━━━━━━━━━━━━━━━━━━<br/>Get direct teammate references first.<br/>If they reveal trust violations → no-hire <i>(Veil)</i>.<br/>If strong-personality friction → small pod structure <i>(Drift)</i>.<br/>The bar for rejection must be evidence,<br/>not pattern-matching <i>(Spark, Anchor)</i> —<br/>but that evidence must come before the offer."]

    style Q fill:#1a1a2e,stroke:#888,color:#f0f0f0
    style V fill:#1a1a2e,stroke:#e05a5a,color:#e05a5a
    style S fill:#1a1a2e,stroke:#f4a23a,color:#f4a23a
    style M fill:#1a1a2e,stroke:#4fc3a1,color:#4fc3a1
    style D fill:#1a1a2e,stroke:#b06ef3,color:#b06ef3
    style A fill:#1a1a2e,stroke:#5ba8f5,color:#5ba8f5
    style P fill:#1a1a2e,stroke:#f0e060,color:#f0e060
```

---

## Project Structure

```
agents-psyche/
├── packages/
│   ├── core/                    # Python trait framework + council graph
│   │   └── psyche/
│   │       ├── council.py       # 6-node LangGraph (fan-out + synthesis)
│   │       ├── agent_subgraphs.py  # Shared prompt + per-trait pipelines
│   │       ├── modifiers.py     # Standalone trait interceptors
│   │       └── interaction_log.py
│   ├── api/                     # FastAPI — POST /api/council
│   └── playground/              # React + Vite live demo + trace UI
├── scripts/dev.sh               # pnpm start — sync deps, free ports, run dev
├── package.json                 # Workspace root (pnpm start)
├── pnpm-workspace.yaml
├── .env.example
├── AGENTS.md                    # Canonical instruction set for AI agents
├── Tech.md                      # Architecture, state schema, API contract
└── pyproject.toml
```

For LangGraph topology, subgraph pipelines, state schema, and API details, see **[Tech.md](./Tech.md)**.

---

## Quick Start

### 1. Clone

```bash
git clone https://github.com/srvkataria/agents-psyche.git
cd agents-psyche
```

### 2. Add your API key

```bash
cp .env.example .env
# Open .env and add your Anthropic API key:
# ANTHROPIC_API_KEY=sk-ant-...
```

### 3. Run everything

One command installs dependencies and starts the API server and playground:

```bash
pnpm start   # playground at http://localhost:5173 (localhost only)
```

For access from another device on Tailscale or your LAN:

```bash
pnpm start --tailscale
```

Open **http://localhost:5173**, type any decision question, and click **Convene Council**. Each agent runs its trait subgraph (multiple Claude calls), then Prism synthesizes a final verdict. Watch the **Interaction trace** panel for full prompts and graph events.

> Requires [pnpm](https://pnpm.io) and Python 3.11+. The script installs `uv` automatically if it is not already on your PATH.

### Access from another device (Tailscale / LAN)

Run with the `--tailscale` flag so the playground binds to all network interfaces (`0.0.0.0`):

```bash
pnpm start --tailscale
```

On another machine in your Tailscale network, open:

```
http://<host-tailscale-ip>:5173
```

Find the host IP with `tailscale ip -4`. When Tailscale is installed, the URL is printed when you start with `--tailscale`. API requests are proxied through Vite — you do not need to expose port 8000 separately.

---

## Running Tests

```bash
uv sync --extra dev
uv run python -m pytest packages/core/tests/ -v
```

---

## License

MIT

---

## Author

Built by **[Saurabh Kataria](https://www.linkedin.com/in/saurabh-k-915a55133/)**
