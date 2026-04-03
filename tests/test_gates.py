"""
Validation Gates — Multi-Level Demonstration

Shows validation at every level of the progressive reveal hierarchy:
  Level 0: No parameters to validate (discover_services)
  Level 1: service_name validated against enum
  Level 2: address, radius validated against constraints
  Level 3: detail_category validated against enum

Run: python tests/test_gates.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from pydantic import ValidationError, Field, create_model
from typing import Annotated, Literal, Optional


# ---------------------------------------------------------------------------
# Recreate the input schemas the way FastMCP does — from type hints
# ---------------------------------------------------------------------------

ServiceName = Literal[
    "data_enrichment", "geocoding", "spatial_analysis", "mapping",
]

DetailCategory = Literal[
    "population", "income", "housing",
    "education", "employment", "health", "spending",
]

ExploreServiceInput = create_model(
    "ExploreServiceInput",
    service_name=(Annotated[ServiceName, Field(description="Service to explore")], ...),
)

DemographicsInput = create_model(
    "DemographicsInput",
    address=(Annotated[str, Field(min_length=5, description="Street address")], ...),
    radius_meters=(Annotated[int, Field(ge=100, le=5000, description="Radius in meters")], 1000),
    detail_category=(Annotated[Optional[DetailCategory], Field(description="Detail category")], None),
)


def divider(title: str) -> None:
    print(f"\n{'='*64}")
    print(f"  {title}")
    print(f"{'='*64}\n")


def test_input(model, description: str, inputs: dict, expect_pass: bool) -> None:
    print(f"  Test: {description}")
    print(f"  Input: {json.dumps(inputs, indent=2)}")

    try:
        validated = model.model_validate(inputs)
        if expect_pass:
            print(f"  Result: ✓ PASSED — {validated.model_dump()}")
        else:
            print(f"  Result: ⚠ PASSED (unexpected) — {validated.model_dump()}")
    except ValidationError as e:
        if not expect_pass:
            errors = e.errors()
            print(f"  Result: ✗ REJECTED by validation gate")
            for err in errors:
                field = " → ".join(str(loc) for loc in err["loc"])
                print(f"    Field: {field}")
                print(f"    Reason: {err['msg']}")
                print(f"    Input value: {err.get('input', 'N/A')}")
        else:
            print(f"  Result: ⚠ REJECTED (unexpected) — {e}")

    print()


def main():
    print("\n" + "╔" + "═"*62 + "╗")
    print("║" + "  VALIDATION GATES — MULTI-LEVEL DEMONSTRATION".center(62) + "║")
    print("║" + "  Schema enforcement at every level of the hierarchy".center(62) + "║")
    print("╚" + "═"*62 + "╝")

    # ------------------------------------------------------------------
    divider("LEVEL 0 — discover_services() — No Gate")
    # ------------------------------------------------------------------

    print("  discover_services() takes no parameters.")
    print("  There's nothing to validate — it's the entry point.")
    print("  Anyone can call it. It reveals the service catalog.")
    print()

    # ------------------------------------------------------------------
    divider("LEVEL 1 — explore_service() — Service Name Gate")
    # ------------------------------------------------------------------

    print("  The agent must provide a valid service_name.")
    print("  The schema enforces an enum of known services.\n")

    test_input(
        ExploreServiceInput,
        "Valid: explore data_enrichment",
        {"service_name": "data_enrichment"},
        expect_pass=True,
    )

    test_input(
        ExploreServiceInput,
        "Valid: explore spatial_analysis",
        {"service_name": "spatial_analysis"},
        expect_pass=True,
    )

    test_input(
        ExploreServiceInput,
        "Invalid: service doesn't exist",
        {"service_name": "weather_forecast"},
        expect_pass=False,
    )

    test_input(
        ExploreServiceInput,
        "Invalid: close but wrong (case sensitive)",
        {"service_name": "Data_Enrichment"},
        expect_pass=False,
    )

    # ------------------------------------------------------------------
    divider("LEVEL 2 — get_demographics() — Address + Radius Gate")
    # ------------------------------------------------------------------

    print("  The agent provides an address and optional radius.")
    print("  Both are validated against schema constraints.\n")

    test_input(
        DemographicsInput,
        "Valid: address only (radius defaults to 1000)",
        {"address": "123 Main Street, San Diego, CA"},
        expect_pass=True,
    )

    test_input(
        DemographicsInput,
        "Invalid: address too short (min 5 chars)",
        {"address": "Hi"},
        expect_pass=False,
    )

    test_input(
        DemographicsInput,
        "Invalid: radius exceeds maximum (5000)",
        {"address": "123 Main Street, San Diego, CA", "radius_meters": 50000},
        expect_pass=False,
    )

    test_input(
        DemographicsInput,
        "Invalid: radius below minimum (100)",
        {"address": "123 Main Street, San Diego, CA", "radius_meters": 10},
        expect_pass=False,
    )

    test_input(
        DemographicsInput,
        "Invalid: missing required address",
        {"radius_meters": 1000},
        expect_pass=False,
    )

    # ------------------------------------------------------------------
    divider("LEVEL 3 — get_demographics(detail) — Category Gate")
    # ------------------------------------------------------------------

    print("  The agent adds a detail_category. The schema enforces")
    print("  it against the enum of valid categories.\n")

    test_input(
        DemographicsInput,
        "Valid: requesting income detail",
        {"address": "123 Main Street, San Diego, CA", "detail_category": "income"},
        expect_pass=True,
    )

    test_input(
        DemographicsInput,
        "Invalid: category not in enum",
        {"address": "123 Main Street, San Diego, CA", "detail_category": "vibes"},
        expect_pass=False,
    )

    test_input(
        DemographicsInput,
        "Invalid: misspelled category",
        {"address": "123 Main Street, San Diego, CA", "detail_category": "populaton"},
        expect_pass=False,
    )

    # ------------------------------------------------------------------
    divider("GATES AT EVERY LEVEL — Summary")
    # ------------------------------------------------------------------

    print("  Level 0: discover_services()     → open entry point, no gate")
    print("  Level 1: explore_service()       → service_name enum gate")
    print("  Level 2: get_demographics()      → address + radius gates")
    print("  Level 3: get_demographics(cat)   → detail_category enum gate")
    print()
    print("  Every gate runs in CODE, outside the LLM.")
    print("  Bad inputs are rejected before the tool function executes.")
    print("  The agent gets a structured error and can retry.")
    print()
    print("  This is what makes MCP a protocol, not just an API.")
    print("  An API sends whatever and hopes. MCP validates and enforces.")
    print()

    # ------------------------------------------------------------------
    divider("THE SCHEMAS THE AGENT SEES")
    # ------------------------------------------------------------------

    print("  explore_service input schema:")
    print(json.dumps(ExploreServiceInput.model_json_schema(), indent=2))
    print()
    print("  get_demographics input schema:")
    print(json.dumps(DemographicsInput.model_json_schema(), indent=2))
    print()


if __name__ == "__main__":
    main()
