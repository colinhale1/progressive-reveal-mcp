"""
Progressive Reveal MCP Server

Demonstrates hierarchical progressive reveal: the agent navigates
layers of capability discovery, where each response reveals the
next set of possibilities.

    Level 0: discover_services()     → What service domains exist?
    Level 1: explore_service(name)   → What tools does this service have?
    Level 2: get_demographics(addr)  → Summary + available detail categories
    Level 3: get_demographics(addr, category) → Deep data for one category

The agent never sees everything at once. At each level it sees 3-5
options, picks one, and the server reveals what's behind that door.
"""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field
from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Mock data
# ---------------------------------------------------------------------------

MOCK_DATA_PATH = Path(__file__).parent / "mock_data.json"
with open(MOCK_DATA_PATH) as f:
    MOCK_DATA = json.load(f)

# ---------------------------------------------------------------------------
# Valid values — these become enums in the schema
# ---------------------------------------------------------------------------

ServiceName = Literal[
    "data_enrichment",
    "geocoding",
    "spatial_analysis",
    "mapping",
]

DetailCategory = Literal[
    "population",
    "income",
    "housing",
    "education",
    "employment",
    "health",
    "spending",
]

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

mcp = FastMCP(
    "platform-services",
    instructions=(
        "This server provides access to platform services through "
        "progressive reveal. Start with discover_services() to see what "
        "service domains are available. Then explore a service to see its "
        "tools. Each step reveals the next set of capabilities."
    ),
)


# ---------------------------------------------------------------------------
# LEVEL 0 — Service Discovery
#
# The agent's entry point. No parameters. Returns the available
# service domains with descriptions. The agent reads the
# descriptions and decides which service is relevant to its task.
# ---------------------------------------------------------------------------


@mcp.tool()
def discover_services() -> dict:
    """Discover available platform services.

    This is your starting point. Call this to see what service domains
    are available and what each one does. Then use explore_service()
    to see the tools within a specific service.
    """
    services = []
    for key, service in MOCK_DATA["services"].items():
        services.append({
            "service_id": key,
            "name": service["name"],
            "description": service["description"],
            "tool_count": len(service["tools"]),
        })

    return {
        "status": "service_catalog",
        "available_services": services,
        "next_step": (
            "Call explore_service() with a service_id to see "
            "what tools are available within that service."
        ),
    }


# ---------------------------------------------------------------------------
# LEVEL 1 — Tool Discovery Within a Service
#
# The agent picked a service. Now the server reveals what tools
# exist within that service. Each tool has a description that
# tells the agent what it does and how to use it.
#
# Gate: service_name is validated against the ServiceName enum.
# If the agent sends "weather_forecast", the call is rejected
# before this function runs.
# ---------------------------------------------------------------------------


@mcp.tool()
def explore_service(
    service_name: Annotated[
        ServiceName,
        Field(
            description=(
                "The service to explore. Must be one of the service_id "
                "values returned by discover_services()."
            ),
        ),
    ],
) -> dict:
    """Explore the tools available within a service.

    Call discover_services() first to see available services and their
    service_id values. Then call this with a service_name to see what
    tools that service offers and how to use them.
    """
    service = MOCK_DATA["services"][service_name]

    tools = []
    for key, tool in service["tools"].items():
        tools.append({
            "tool_name": tool["name"],
            "description": tool["description"],
        })

    return {
        "status": "tool_catalog",
        "service": {
            "service_id": service_name,
            "name": service["name"],
            "description": service["description"],
        },
        "available_tools": tools,
        "next_step": (
            "Call the tool you need directly by name. For example, "
            "if you need demographic data, call get_demographics() "
            "with an address."
        ),
    }


# ---------------------------------------------------------------------------
# LEVEL 2/3 — get_demographics (Progressive Reveal Within a Tool)
#
# Level 2 (no detail_category): Returns summary + available categories.
#   The agent discovers what detail is available for this location.
#
# Level 3 (with detail_category): Returns deep data for that category.
#   The agent uses knowledge from Level 2 to make a valid request.
#
# Gate: address validated (min 5 chars), radius validated (100-5000),
#   detail_category validated against the DetailCategory enum.
# ---------------------------------------------------------------------------


@mcp.tool()
def get_demographics(
    address: Annotated[
        str,
        Field(
            description="Street address to look up demographics for. "
            "Example: '123 Main Street, San Diego, CA'",
            min_length=5,
        ),
    ],
    radius_meters: Annotated[
        int,
        Field(
            description="Search radius in meters around the geocoded address. "
            "Must be between 100 and 5000.",
            ge=100,
            le=5000,
        ),
    ] = 1000,
    detail_category: Annotated[
        DetailCategory | None,
        Field(
            description=(
                "Specific data category for detailed results. "
                "Leave empty on your first call to get a summary and "
                "discover what categories are available for this location."
            ),
        ),
    ] = None,
) -> dict:
    """Get demographic data for a location using progressive reveal.

    STEP 1 — Call with just an address to receive:
      - A demographic summary (population, median income, etc.)
      - A list of available detail categories for this location
      - A query context with geocoded location data

    STEP 2 — Call again with a detail_category from the list
    to receive in-depth data for that category.
    """

    address_data = MOCK_DATA["addresses"].get(address)

    if not address_data:
        available = list(MOCK_DATA["addresses"].keys())
        return {
            "status": "error",
            "error_type": "address_not_found",
            "message": f"Could not geocode address: '{address}'",
            "suggestion": "Try one of these known addresses for the demo",
            "known_addresses": available,
        }

    query_context = {
        "original_address": address,
        "geocoded": address_data["geocoded"],
        "radius_meters": radius_meters,
        "data_vintage": address_data["summary"]["data_vintage"],
    }

    # LEVEL 2 — Summary + Category Discovery
    if detail_category is None:
        return {
            "status": "summary",
            "query_context": query_context,
            "summary": address_data["summary"],
            "available_detail_categories": list(
                address_data["detail_categories"].keys()
            ),
            "next_step": (
                "To get detailed data, call get_demographics again with "
                "the same address and set detail_category to one of the "
                "available categories listed above."
            ),
        }

    # LEVEL 3 — Category Detail
    query_context["detail_category"] = detail_category
    category_data = address_data["detail_categories"][detail_category]

    return {
        "status": "detail",
        "query_context": query_context,
        "category": detail_category,
        "data": category_data,
        "other_available_categories": [
            c
            for c in address_data["detail_categories"]
            if c != detail_category
        ],
    }


# ---------------------------------------------------------------------------
# Stub tools — these exist to show the agent has choices within
# data_enrichment, but aren't the focus of the demo.
# ---------------------------------------------------------------------------


@mcp.tool()
def enrich_layer(
    layer_url: Annotated[
        str,
        Field(description="URL of the hosted feature layer to enrich"),
    ],
    variables: Annotated[
        list[str],
        Field(
            description="Data variables to append (e.g., 'TotalPopulation', 'MedianIncome')"
        ),
    ],
) -> dict:
    """Add demographic and socioeconomic columns to an existing feature layer.

    Appends the specified data variables as new fields to each feature
    based on its geometry. Requires a hosted feature layer URL and a
    list of variable names.
    """
    return {
        "status": "stub",
        "message": (
            "This is a stub for the demo. In production, this would "
            "call the data enrichment API to enrich the layer."
        ),
        "layer_url": layer_url,
        "requested_variables": variables,
    }


@mcp.tool()
def build_report(
    address: Annotated[
        str,
        Field(description="Street address for the report center point", min_length=5),
    ],
    radius_meters: Annotated[
        int,
        Field(description="Report area radius in meters", ge=100, le=10000),
    ] = 1000,
    report_type: Annotated[
        Literal["executive_summary", "full_demographic", "market_potential"] | None,
        Field(description="Type of report to generate"),
    ] = None,
) -> dict:
    """Generate a formatted demographic report for a location.

    Call without report_type first to see available report formats.
    Then call with a specific report_type to generate the report.
    """
    if report_type is None:
        return {
            "status": "report_options",
            "available_report_types": [
                {
                    "type": "executive_summary",
                    "description": "2-page overview with key demographics and market indicators",
                },
                {
                    "type": "full_demographic",
                    "description": "Comprehensive demographic profile with all data categories",
                },
                {
                    "type": "market_potential",
                    "description": "Consumer spending analysis with market opportunity scores",
                },
            ],
            "next_step": "Call build_report again with a report_type to generate the report.",
        }

    return {
        "status": "stub",
        "message": (
            f"This is a stub for the demo. In production, this would "
            f"generate a {report_type} report for {address}."
        ),
    }


@mcp.tool()
def create_comparison(
    addresses: Annotated[
        list[str],
        Field(
            description="Two or more addresses to compare",
            min_length=2,
        ),
    ],
    categories: Annotated[
        list[DetailCategory] | None,
        Field(description="Specific categories to compare. Omit for overview comparison."),
    ] = None,
) -> dict:
    """Compare demographic profiles across two or more locations.

    Returns a side-by-side analysis highlighting significant differences.
    Provide at least two addresses. Optionally specify which detail
    categories to include in the comparison.
    """
    return {
        "status": "stub",
        "message": (
            "This is a stub for the demo. In production, this would "
            "compare demographics across the provided locations."
        ),
        "addresses": addresses,
        "categories": categories,
    }


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="stdio")
