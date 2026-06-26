"""
Psyche API — FastAPI server that exposes the Council over HTTP.

Run:
    cd packages/api
    uvicorn server:app --reload --port 8000

Requires ANTHROPIC_API_KEY in the root .env or packages/core/.env
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure the core package is importable when running from packages/api/
_core_path = str(Path(__file__).resolve().parent.parent / "core")
if _core_path not in sys.path:
    sys.path.insert(0, _core_path)

from dotenv import load_dotenv

# Load .env from multiple locations (first match wins for each var)
load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")
load_dotenv(Path(__file__).resolve().parent.parent / "core" / ".env")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from psyche import Council
from psyche.traits import AGENT_IDENTITIES

app = FastAPI(title="Psyche Council API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CouncilRequest(BaseModel):
    question: str
    model: str | None = None


class AgentResponse(BaseModel):
    trait: str
    name: str
    symbol: str
    response: str | None


class CouncilResponse(BaseModel):
    question: str
    agents: list[AgentResponse]
    synthesis: str | None
    trait_log: list[dict]
    interaction_log: list[dict]


@app.get("/api/health")
async def health():
    has_key = bool(os.getenv("ANTHROPIC_API_KEY"))
    return {"status": "ok", "api_key_configured": has_key}


@app.post("/api/council", response_model=CouncilResponse)
async def run_council(req: CouncilRequest):
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise HTTPException(
            status_code=500,
            detail="ANTHROPIC_API_KEY not set. Add it to your .env file.",
        )

    council = Council(model_name=req.model)
    result = await council.run(req.question)

    council_responses = result.get("council_responses") or {}
    agents = []
    for trait_name, response_text in council_responses.items():
        identity = AGENT_IDENTITIES.get(trait_name, {})
        agents.append(AgentResponse(
            trait=trait_name,
            name=identity.get("name", trait_name),
            symbol=identity.get("symbol", "???"),
            response=response_text,
        ))

    return CouncilResponse(
        question=req.question,
        agents=agents,
        synthesis=result.get("synthesis"),
        trait_log=result.get("trait_log") or [],
        interaction_log=result.get("interaction_log") or [],
    )
