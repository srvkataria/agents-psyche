"""
Example: AWS deployment decision council.

Run from repo root:
    cd packages/core && python -m examples.aws_decision

Requires ANTHROPIC_API_KEY in packages/core/.env
"""

from __future__ import annotations

import asyncio
import os
import sys

# Allow running from packages/core/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "../.env"))

from psyche import Council
from psyche.traits import AGENT_IDENTITIES


QUESTION = (
    "We have a critical hotfix ready. Should we deploy to the AWS production "
    "environment tonight at 11pm with a 30-minute maintenance window, "
    "given that the fix is unverified on staging?"
)


def _print_council_result(result: dict) -> None:
    print("\n" + "=" * 70)
    print("PSYCHE COUNCIL — AWS DEPLOYMENT DECISION")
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
    print("\n[PRI] PRISM — SYNTHESIS:")
    print(f"  {result.get('synthesis', 'No synthesis available.')}")

    print("\n" + "-" * 70)
    print(f"\nTrait log entries: {len(result.get('trait_log') or [])}")

    blocked = result.get("blocked")
    if blocked:
        print(f"\n⚠ EXECUTION BLOCKED: {result.get('block_reason')}")

    print()


async def main() -> None:
    council = Council()
    print(f"Running council with model: {council.model_name}")
    print("Dispatching to all agents in parallel...\n")
    result = await council.run(QUESTION)
    _print_council_result(result)


if __name__ == "__main__":
    asyncio.run(main())
