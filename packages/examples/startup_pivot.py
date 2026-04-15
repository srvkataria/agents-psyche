"""
Example: Startup pivot decision council.

Run from repo root:
    cd packages/core && python -m examples.startup_pivot

Requires ANTHROPIC_API_KEY in packages/core/.env
"""

from __future__ import annotations

import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))

from psyche import Council
from psyche.traits import AGENT_IDENTITIES


QUESTION = (
    "Our B2B SaaS has $200k runway left — roughly 3 months. "
    "Growth has stalled at $8k MRR for 4 months. "
    "Should we pivot to a consumer app targeting the same problem space, "
    "or stay the course with B2B and focus on sales execution?"
)


def _print_council_result(result: dict) -> None:
    print("\n" + "=" * 70)
    print("PSYCHE COUNCIL — STARTUP PIVOT DECISION")
    print("=" * 70)
    print(f"\nQuestion: {QUESTION}\n")
    print("-" * 70)

    responses = result.get("council_responses") or {}
    for trait_name, response in responses.items():
        identity = AGENT_IDENTITIES[trait_name]
        name = identity["name"]
        symbol = identity["symbol"]
        if response:
            print(f"\n[{symbol}] {name} ({trait_name}):")
            print(f"  {response}")
        else:
            print(f"\n[{symbol}] {name}: (no response — agent failed)")

    print("\n" + "-" * 70)
    print("\n[LOG] LOGOS — SYNTHESIS:")
    print(f"  {result.get('synthesis', 'No synthesis available.')}")
    print()


async def main() -> None:
    council = Council()
    print(f"Running council with model: {council.model_name}")
    print("Dispatching to all agents in parallel...\n")
    result = await council.run(QUESTION)
    _print_council_result(result)


if __name__ == "__main__":
    asyncio.run(main())
