"""
Progressive Reveal — Full Navigation Demo

Walks through all four levels of hierarchical capability discovery,
showing how the agent navigates from "What services exist?" down to
"Give me detailed income data for this address."

Then shows why this navigation creates a context management problem
and how A2A with object handoffs solves it.

Run: python tests/test_progressive_reveal.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from server import (
    discover_services,
    explore_service,
    get_demographics,
)


def print_json(data: dict, indent: int = 2) -> None:
    print(json.dumps(data, indent=indent))


def step_header(level: str, title: str) -> None:
    print(f"\n{'─'*64}")
    print(f"  {level}: {title}")
    print(f"{'─'*64}\n")


def main():
    print("\n" + "╔" + "═"*62 + "╗")
    print("║" + "  PROGRESSIVE REVEAL — FULL NAVIGATION".center(62) + "║")
    print("║" + "  From service discovery to detailed data".center(62) + "║")
    print("╚" + "═"*62 + "╝")

    print("""
  Scenario: A user asks "What is the income breakdown near
  123 Main Street, San Diego?"

  The agent needs to navigate from knowing nothing about platform
  services to returning validated income data. Watch how the
  protocol reveals capabilities at each step.
""")

    # ==================================================================
    # LEVEL 0 — Service Discovery
    # ==================================================================

    step_header("LEVEL 0", "SERVICE DISCOVERY — What's available?")

    print("  The agent starts here. It calls discover_services() with")
    print("  no parameters. It doesn't know what platform offers yet.\n")
    print("  Agent calls: discover_services()\n")

    level_0 = discover_services()
    print("  Server responds:")
    print_json(level_0)

    print("\n  ┌─────────────────────────────────────────────────────┐")
    print("  │  The agent now sees 4 service domains. It reads     │")
    print("  │  the descriptions and reasons: 'I need demographic  │")
    print("  │  data — Data Enrichment sounds right.'                │")
    print("  │                                                     │")
    print("  │  It did NOT know Data Enrichment existed 10 seconds   │")
    print("  │  ago. The server revealed it.                       │")
    print("  └─────────────────────────────────────────────────────┘")

    # ==================================================================
    # LEVEL 1 — Tool Discovery
    # ==================================================================

    step_header("LEVEL 1", "TOOL DISCOVERY — What can Data Enrichment do?")

    print("  The agent picks data_enrichment and explores its tools.\n")
    print("  Agent calls: explore_service('data_enrichment')\n")

    level_1 = explore_service(service_name="data_enrichment")
    print("  Server responds:")
    print_json(level_1)

    print("\n  ┌─────────────────────────────────────────────────────┐")
    print("  │  Now the agent sees 4 tools within Data Enrichment.   │")
    print("  │  It reads: 'get_demographics — population, income,  │")
    print("  │  housing data.' That's what I need.                 │")
    print("  │                                                     │")
    print("  │  The agent didn't see these tools at Level 0.       │")
    print("  │  They were revealed when it explored the service.   │")
    print("  │  THIS is progressive reveal of capabilities.        │")
    print("  └─────────────────────────────────────────────────────┘")

    # ==================================================================
    # LEVEL 2 — Demographics Summary + Category Discovery
    # ==================================================================

    address = "123 Main Street, San Diego, CA"

    step_header("LEVEL 2", "DEMOGRAPHICS SUMMARY — What detail is available?")

    print(f"  Agent calls: get_demographics('{address}')\n")

    level_2 = get_demographics(address=address)
    print("  Server responds:")
    print_json(level_2)

    print("\n  ┌─────────────────────────────────────────────────────┐")
    print("  │  The agent gets summary data AND discovers 7 detail │")
    print("  │  categories it can drill into. It sees 'income' in  │")
    print("  │  the list — that's what the user asked about.       │")
    print("  │                                                     │")
    print("  │  Three levels of progressive reveal so far:         │")
    print("  │    Level 0: 'Data Enrichment exists'                  │")
    print("  │    Level 1: 'get_demographics exists'               │")
    print("  │    Level 2: 'income detail is available'            │")
    print("  │  Each level revealed the next set of doors.         │")
    print("  └─────────────────────────────────────────────────────┘")

    # ==================================================================
    # LEVEL 3 — Detailed Income Data
    # ==================================================================

    step_header("LEVEL 3", "DETAILED DATA — Income breakdown")

    print(f"  Agent calls: get_demographics('{address}', detail_category='income')\n")

    level_3 = get_demographics(address=address, detail_category="income")
    print("  Server responds:")
    print_json(level_3)

    print("\n  ┌─────────────────────────────────────────────────────┐")
    print("  │  The agent now has the validated income data the    │")
    print("  │  user asked for. Every value came from the tool,    │")
    print("  │  not from LLM training knowledge.                  │")
    print("  │                                                     │")
    print("  │  The query_context confirms provenance — geocoded   │")
    print("  │  location, radius, data vintage, category.         │")
    print("  └─────────────────────────────────────────────────────┘")

    # ==================================================================
    # CONTEXT CHURN — The Problem
    # ==================================================================

    print("\n\n" + "╔" + "═"*62 + "╗")
    print("║" + "  CONTEXT CHURN — Now Look at What's in Memory".center(62) + "║")
    print("╚" + "═"*62 + "╝")

    # Calculate what's sitting in the agent's context
    all_calls = [
        ("discover_services()", level_0),
        ("explore_service('data_enrichment')", level_1),
        ("get_demographics(address)", level_2),
        ("get_demographics(address, 'income')", level_3),
    ]

    total_chars = 0
    print("\n  The agent's context now contains:\n")
    for i, (call_desc, response) in enumerate(all_calls, 1):
        response_str = json.dumps(response)
        chars = len(call_desc) + len(response_str)
        total_chars += chars
        print(f"    {i}. {call_desc}")
        print(f"       → {len(response_str):,} chars of response")

    print(f"\n  Total context from navigation: ~{total_chars:,} characters")
    print(f"  Number of round trips: {len(all_calls)}")

    print("""
  And that's just for ONE piece of data (income for one address).
  If the user also wants housing data, population data, or data
  for a second address — the context grows with every call.

  Now imagine the agent also needs to call Spatial Analysis for
  drive times, and Map Services to update a layer. Each domain
  adds its own navigation. The context fills up with intermediate
  work the orchestrator doesn't need.
""")

    # ==================================================================
    # THE SOLUTION — A2A with Object Handoff
    # ==================================================================

    print("╔" + "═"*62 + "╗")
    print("║" + "  THE SOLUTION — A2A with Object Handoff".center(62) + "║")
    print("╚" + "═"*62 + "╝")

    # What the orchestrator would receive from a sub-agent
    handoff_result = {
        "task": "demographics_lookup",
        "status": "complete",
        "location": {
            "address": "123 Main St, San Diego, CA 92101",
            "latitude": 32.7157,
            "longitude": -117.1611,
        },
        "summary": level_2["summary"],
        "income_detail": level_3["data"],
        "data_vintage": "2023 ACS 5-Year Estimates",
        "source": "platform Data Enrichment via MCP",
    }
    handoff_str = json.dumps(handoff_result)

    print(f"""
  ┌─────────────────────────────────────────────────────────────┐
  │  WITHOUT A2A — Orchestrator calls MCP tools directly        │
  │                                                             │
  │  Orchestrator context contains:                             │
  │    • discover_services() call + response                    │
  │    • explore_service() call + response                      │
  │    • get_demographics() summary call + response             │
  │    • get_demographics() detail call + response              │
  │    = ~{total_chars:,} characters of navigation noise              │
  └─────────────────────────────────────────────────────────────┘

  ┌─────────────────────────────────────────────────────────────┐
  │  WITH A2A — Sub-agent does the navigation, hands back result│
  │                                                             │
  │  Orchestrator context contains:                             │
  │    • ONE structured result from the demographics sub-agent  │
  │    = ~{len(handoff_str):,} characters of clean, validated data          │
  └─────────────────────────────────────────────────────────────┘
""")

    ratio = total_chars / len(handoff_str) if len(handoff_str) > 0 else 0

    print(f"  Context reduction: {ratio:.1f}x less noise in the orchestrator\n")

    print("  The object handoff:")
    print_json(handoff_result)

    print("""
  ┌─────────────────────────────────────────────────────────────┐
  │  The sub-agent's context is disposable. It navigated the    │
  │  platform service hierarchy, validated at every gate, got the   │
  │  data, and returned ONE clean object. The orchestrator      │
  │  never saw discover_services(). Never saw explore_service().│
  │  Never saw the summary call. Just the final result.         │
  │                                                             │
  │  MCP provides the protocol — discovery, validation, reveal. │
  │  A2A provides the isolation — clean context, clean handoff. │
  │  Together they solve both reliability AND scalability.      │
  └─────────────────────────────────────────────────────────────┘

  Research:
    • 'Lost in the Middle' — LLM accuracy drops when relevant info
      is buried in long context (Liu et al., TACL 2024)
    • 'Context Length Alone Hurts' — Performance degrades 14-85%
      as context grows (EMNLP 2025)
    • Anthropic: 58 tools consumed ~55K tokens before any
      conversation. Tool Search reduced this by 85%.

  See docs/references/README.md for full citations.
""")


if __name__ == "__main__":
    main()
