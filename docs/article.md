# Stop Treating MCP Like an API — Progressive Reveal Is the Pattern You're Missing

Most teams adopting MCP (Model Context Protocol) are using it like a fancy API wrapper. They define tools, expose them to an agent, and call it a day. The agent has 30 tools in its context window, picks the one it thinks is right, and sends whatever inputs it can assemble.

That works — until it doesn't. Tool selection degrades. Hallucinated parameters creep in. The agent's context fills with intermediate noise. And everyone shrugs: "You can't force an LLM to do anything."

But MCP wasn't designed to force the LLM. It was designed to *guide* it. There's a pattern baked into the protocol that most implementations ignore: **progressive reveal**.

<!-- DIAGRAM 1: API vs MCP -->

## What Progressive Reveal Actually Is

An API is passive. The caller must already know what endpoints exist, what parameters they accept, and what to do with the response. The API sits there and waits.

MCP is active. The server **progressively reveals capabilities** — each response tells the agent what it can do next. The agent doesn't need to know everything upfront. It discovers capabilities through the protocol, layer by layer, guided at every step.

Here's the full shape. An agent starts knowing nothing about a platform's services and navigates to validated demographic data in four levels:

<!-- DIAGRAM 2: Progressive Reveal Flow -->

Each level reveals the doors behind it:

- **Level 0**: The agent calls `discover_services()`. The server responds with available service domains — data enrichment, geocoding, spatial analysis, mapping. The agent didn't know any of these existed.
- **Level 1**: The agent picks data enrichment and calls `explore_service("data_enrichment")`. The server reveals 4 tools within that service. These tools weren't visible at Level 0.
- **Level 2**: The agent calls `get_demographics(address)`. The server returns a summary *and a list of detail categories available for this location*. The agent now knows it can request income, housing, education detail — because the server told it, not because of training data.
- **Level 3**: The agent calls `get_demographics(address, "income")`. Validated detail data comes back.

Four levels. Each one revealed what the agent couldn't have known before. The protocol taught the agent which questions to ask.

## The Validation Gates

At every level, a validation gate runs **in code, outside the LLM**. This is the part most people miss when they say "you can't force an LLM's output."

MCP doesn't try to force the LLM. It *checks* the LLM. The agent generates what it generates. Then a programmatic validation layer — running in code, completely separate from the model — either passes it or rejects it.

<!-- DIAGRAM 3: Validation Gates -->

When the agent sends `service_name: "weather_forecast"`, the gate rejects it immediately. The tool function never runs. No bad data enters the system. The agent receives a structured error — which field failed, what the valid values are, what it sent — and retries with corrected inputs.

This is the difference between MCP and a descriptive API:

- **Descriptive API**: Send whatever, hope it works. Fail silently or return garbage.
- **MCP**: Validated against schema — rejected if wrong. Structured error, agent retries.

One is a suggestion. The other is enforcement.

### What the validation layer looks like

The Python MCP SDK does this automatically through Pydantic. When you define a tool with type hints and Field constraints, the SDK generates JSON schemas for the agent and validates every input before your function runs:

```python
from typing import Annotated, Literal
from pydantic import Field
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("my-server")

DetailCategory = Literal[
    "population", "income", "housing",
    "education", "employment", "health", "spending",
]

@mcp.tool()
def get_demographics(
    address: Annotated[str, Field(
        description="Street address to look up",
        min_length=5,
    )],
    radius_meters: Annotated[int, Field(
        description="Search radius in meters",
        ge=100,
        le=5000,
    )] = 1000,
    detail_category: Annotated[DetailCategory | None, Field(
        description="Specific category for detailed data. "
        "Leave empty to get a summary and discover available categories.",
    )] = None,
) -> dict:
    """Get demographic data with progressive reveal."""
    # This function ONLY runs if all inputs pass validation.
    # Bad inputs are rejected before we get here.
    ...
```

The `Literal` type becomes an enum in the schema. The `Field` constraints become `minimum`, `maximum`, `minLength` constraints. The agent sees these constraints when it discovers the tool. The validation layer enforces them when the agent calls it. Your function only runs with clean, validated inputs.

## Where This Breaks Down: Context Churn

Progressive reveal works. The agent is guided at every step, validated at every gate. But there's a cost nobody talks about: **every call and response stays in the agent's context window**.

<!-- DIAGRAM 4: Context Churn -->

After navigating four levels to get income data, the agent's context contains ~4,100 characters. Only ~780 of that is the actual answer. The rest is navigation — service discovery, tool exploration, summary calls — intermediate work the agent needed to *get* the data, not data it needs to *give* the answer.

And that's for one piece of data from one service. If the user also wants housing detail, or data from a second location, or drive time analysis from a different service domain — each adds its own multi-level navigation. The context fills with intermediate noise.

The research on this is clear:

- **"Lost in the Middle"** (Liu et al., TACL 2024) — LLM accuracy drops significantly when relevant information is buried in long context. It doesn't matter that the data is "in there somewhere." Position matters as much as presence.
- **"Context Length Alone Hurts"** (EMNLP 2025) — Even with perfect retrieval, performance degrades 14–85% as context length grows. Not because the model can't find the information — because sheer length alone degrades output quality.
- **"Context Rot"** (Chroma Research) — LLMs weight all context equally. Unlike humans, they cannot selectively filter noise. Every intermediate token competes for attention with the tokens that actually matter.
- **Anthropic's engineering blog** — A 58-tool MCP setup consumed ~55K tokens before any conversation started. On-demand tool discovery reduced this by 85%.

Progressive reveal helps — the agent only sees 3-5 options at each level instead of 50 tools at once. But the navigation churn still accumulates.

## The Solution: A2A with Object Handoffs

This is where MCP meets A2A (Agent-to-Agent protocol). Instead of the orchestrator navigating the MCP hierarchy directly, it delegates to a **focused sub-agent**.

The sub-agent does all the work — service discovery, tool exploration, progressive reveal, validation retries — in its own **isolated context**. When it's done, it returns one structured result: an **object handoff**.

The orchestrator never sees the intermediate calls. Its context stays clean.

<!-- DIAGRAM 5: Architecture Comparison -->

The numbers are concrete. Direct MCP calls: ~4,100 characters of navigation noise in the orchestrator's context. Sub-agent with object handoff: ~765 characters of clean, validated data. That's a **5.4x reduction** in context noise — and it scales linearly as you add more service domains.

<!-- DIAGRAM 6: Full Architecture -->

The pattern:

1. **User** asks the orchestrator a question
2. **Orchestrator** delegates to a domain-specific sub-agent via A2A
3. **Sub-agent** connects to the relevant MCP server, navigates the progressive reveal hierarchy, validates at every gate, gets the data
4. **Sub-agent** returns one structured result — the object handoff
5. **Orchestrator** receives the clean result. It never saw `discover_services()`. Never saw `explore_service()`. Just the validated answer.
6. The sub-agent's context is **disposed**. It did its job and is gone.

Two protocols, two concerns:

- **MCP** handles agent-to-tool communication — discovery, validation, progressive reveal
- **A2A** handles context management — isolating work into focused sub-agents that return clean results

## Try It Yourself

I built a working Python MCP server that demonstrates this entire pattern. It uses mock data — no API keys or credentials needed. You can clone it, run the tests, and see progressive reveal and validation gates in action.

**The repo**: [github.com/colinhale1/progressive-reveal-mcp](https://github.com/colinhale1/progressive-reveal-mcp)

```bash
# Setup
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# See the full 4-level navigation + context comparison
python3 tests/test_progressive_reveal.py

# See validation gates accepting and rejecting at every level
python3 tests/test_gates.py

# Connect with MCP Inspector
npx @modelcontextprotocol/inspector python3 src/server.py
```

The server implements:
- `discover_services()` — Level 0, service catalog
- `explore_service(name)` — Level 1, tool discovery within a service
- `get_demographics(address, category?)` — Levels 2-3, progressive reveal within a tool
- Plus stub tools (`enrich_layer`, `build_report`, `create_comparison`) so the agent has real choices

## The Takeaway

MCP is not an API wrapper. It's a protocol that actively shapes how agents reason. Progressive reveal — layered capability discovery with validation gates at every boundary — is the pattern that makes it work.

But progressive reveal alone creates context churn. Every navigation step stays in the agent's context window, and research shows that degrades output quality measurably. The solution is combining MCP with A2A: focused sub-agents that navigate the protocol in isolated contexts and return clean results through object handoffs.

If you're building MCP servers today, design for progressive reveal from the start. Your future architecture — the one with multiple service domains, orchestrator agents, and context isolation — will thank you.

---

*The working code, interactive walkthrough, and full research citations are available in the [GitHub repo](https://github.com/colinhale1/progressive-reveal-mcp).*

<!-- DIAGRAM 7: Research Citations (optional) -->
