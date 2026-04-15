"""
Example: Code review / merge decision council.

Run from repo root:
    cd packages/core && python -m examples.code_review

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
    "A PR fixes a critical production bug that is causing 5% of user sessions "
    "to fail silently. The fix has 80% test coverage — below our 90% standard. "
    "The PR author says the uncovered 20% is 'legacy error-handling paths'. "
    "Should we merge it now or block until coverage reaches 90%?"
)


def _print_council_result(result: dict) -> None:
    print("\n" + "=" * 70)
    print("PSYCHE COUNCIL — CODE REVIEW / MERGE DECISION")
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

    # Show trait log summary
    trait_log = result.get("trait_log") or []
    if trait_log:
        print(f"\nTrait decisions ({len(trait_log)} entries):")
        for entry in trait_log:
            print(
                f"  [{entry.get('trait', '?'):12s}] "
                f"{entry.get('decision', '?'):30s} — "
                f"{entry.get('reason', '')[:60]}"
            )
    print()


async def main() -> None:
    council = Council()
    print(f"Running council with model: {council.model_name}")
    print("Dispatching to all agents in parallel...\n")
    result = await council.run(QUESTION)
    _print_council_result(result)


if __name__ == "__main__":
    asyncio.run(main())
