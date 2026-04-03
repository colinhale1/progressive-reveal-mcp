# Architecting Agent-to-Agent Systems with MCP and A2A

*How progressive reveal and object handoffs keep agent context clean at scale*

When I started building MCP servers, I treated them like APIs — define some tools, expose them to an agent, done. It worked for simple cases. But as the tool count grew and agents started chaining calls across multiple services, things got noisy. Tool selection got worse. The agent's context filled with intermediate data it didn't need. Responses started to drift. I spent more time debugging agent behavior than building features.

The turning point was understanding that MCP isn't just an interface for agents to call tools. It's a protocol that can actively guide an agent's reasoning. And when you pair it with A2A (Agent-to-Agent protocol) for context isolation, you get an architecture that stays clean as it scales.

This article walks through the pattern I landed on, so you can skip the part where you stare at your agent's context window wondering why it forgot what it was doing (I am looking at you directly copilot, claude you are fine). There's a working Python MCP server you can clone and run yourself.

![API vs MCP comparison](images/diagram-1-api-vs-mcp.png)

## Progressive Reveal — Letting the Server Guide the Agent

With a typical API, the caller needs to already know what endpoints exist, what parameters they take, and what to do with the response. The caller is on its own.

MCP can work differently. Instead of exposing every tool upfront, the server **progressively reveals capabilities** — each response tells the agent what it can do next. The agent discovers what's available layer by layer, guided by the protocol at every step.

Here's what that looks like in practice. An agent starts knowing nothing about a platform's services and navigates to validated demographic data in four levels:

![Progressive reveal — 4 levels of capability discovery](images/diagram-2-progressive-reveal-flow.png)

Each level reveals the next set of possibilities:

- **Level 0**: The agent calls `discover_services()`. The server responds with available service domains — data enrichment, geocoding, spatial analysis, mapping. The agent didn't know any of these existed until the server told it.
- **Level 1**: The agent picks data enrichment and calls `explore_service("data_enrichment")`. The server reveals 4 tools within that service. These weren't visible at Level 0.
- **Level 2**: The agent calls `get_demographics(address)`. The server returns a summary along with a list of detail categories available for this location — population, income, housing, education, and more. The agent knows what to request next because the server told it, not because of training data.
- **Level 3**: The agent calls `get_demographics(address, "income")` and gets validated detail data back.

Four levels. Each one surfaced information the agent couldn't have known before. The protocol taught the agent which questions to ask.

## Validation Gates — Checking the Agent at Every Level

At every level, a validation gate runs **in code, outside the LLM**. This is worth emphasizing: MCP doesn't try to force the LLM to produce correct output. It checks the output programmatically and rejects anything that doesn't conform to the schema.

![Validation gates at every level](images/diagram-3-validation-gates.png)

If the agent sends `service_name: "weather_forecast"`, the gate rejects it before the tool function runs. No bad data enters the system. The agent receives a structured error explaining which field failed, what the valid values are, and what it sent. It can retry with corrected inputs.

This validation-and-retry loop is a meaningful difference from a typical API:

- **API**: Send whatever, hope it works. Errors are often ambiguous or silent.
- **MCP with gates**: Validated against schema, rejected if wrong. The agent gets a clear, structured error and retries.

### What this looks like in code

The Python MCP SDK handles validation automatically through Pydantic. You define tools with type hints and Field constraints, and the SDK generates JSON schemas for the agent while validating every input before your function runs:

![Validation layer code example](images/code-1-validation-example.png)

The `Literal` type becomes an enum in the schema. The `Field` constraints become `minimum`, `maximum`, `minLength` rules. The agent sees these constraints when it discovers the tool, and the validation layer enforces them on every call. Your function only ever receives clean, validated inputs.

## The Context Churn Problem

Progressive reveal works well for guiding the agent. But there's a practical cost: **every call and response stays in the agent's context window**.

![Context churn after navigation](images/diagram-4-context-churn.png)

After navigating four levels to get income data, the agent's context contains around 4,100 characters. Only about 780 of that is the actual answer. The rest is navigation — service discovery, tool exploration, summary calls — intermediate work the agent needed to *get* the answer, not the answer itself.

And that's for one piece of data from one service. If the user also asks for housing detail, data for a second location, or drive time analysis from a different service domain, each adds its own multi-level navigation. The context fills up with intermediate work.

Research helps quantify why this matters:

- **"Lost in the Middle"** (Liu et al., TACL 2024) found that LLM accuracy drops when relevant information is buried in long context. Position in the context window matters as much as whether the information is present at all.
- **"Context Length Alone Hurts"** (EMNLP 2025) showed that performance degrades 14–85% as context length grows — even with perfect retrieval. Sheer length alone degrades output quality.
- **"Context Rot"** (Chroma Research) demonstrated that LLMs weight all context equally. Unlike humans, they can't selectively filter noise. Every intermediate token competes for attention.
- **Anthropic's engineering blog** reported that a 58-tool MCP setup consumed ~55K tokens before any conversation started. On-demand tool discovery reduced this by 85%.

Progressive reveal keeps the tool count manageable at each level. But the navigation churn still accumulates in the agent's context.

## The Architecture: A2A with Object Handoffs

This is where MCP and A2A (Agent-to-Agent protocol) come together. Instead of the orchestrator navigating the MCP hierarchy directly, it delegates to a **focused sub-agent** via A2A.

The sub-agent does all the work — service discovery, tool exploration, progressive reveal, validation retries — in its own **isolated context**. When it's done, it returns one structured result: an **object handoff**.

The orchestrator never sees the intermediate calls. Its context stays focused on what matters.

![Direct calls vs sub-agent with object handoff](images/diagram-5-architecture-comparison.png)

The numbers tell the story. Direct MCP calls put ~4,100 characters of navigation noise in the orchestrator's context. A sub-agent with an object handoff delivers ~765 characters of clean, validated data. That's a **5.4x reduction** in context noise — and it scales linearly as you add more service domains.

![MCP + A2A full architecture](images/diagram-6-full-architecture.png)

Here's the flow:

1. **User** asks the orchestrator a question
2. **Orchestrator** delegates to a domain-specific sub-agent via A2A
3. **Sub-agent** connects to the relevant MCP server, navigates the progressive reveal hierarchy, validates at every gate, and gets the data
4. **Sub-agent** returns one structured result — the object handoff
5. **Orchestrator** receives the clean result. It never saw `discover_services()` or `explore_service()`. Just the validated answer.
6. The sub-agent's context is **disposed**. It did its job and is gone.

Two protocols, two concerns:

- **MCP** handles agent-to-tool communication — discovery, validation, progressive reveal
- **A2A** handles context management — isolating work into focused sub-agents that return clean results

## Try It Yourself

I built a working Python MCP server that demonstrates this pattern end to end. It uses mock data so there are no API keys or credentials needed. You can clone it, run the tests, and see the progressive reveal and validation gates in action.

**The repo**: [github.com/colinhale1/progressive-reveal-mcp](https://github.com/colinhale1/progressive-reveal-mcp)

![Setup and run commands](images/code-2-setup-and-run.png)

The server implements:

- `discover_services()` — Level 0, service catalog
- `explore_service(name)` — Level 1, tool discovery within a service
- `get_demographics(address, category?)` — Levels 2-3, progressive reveal within a tool
- Plus stub tools (`enrich_layer`, `build_report`, `create_comparison`) so the agent has real choices at each level

## Wrapping Up

Progressive reveal gives your MCP server the ability to guide agent reasoning — layered capability discovery with validation gates at every boundary. But on its own, it creates context churn as the navigation steps accumulate.

Pairing MCP with A2A solves this. Focused sub-agents navigate the protocol in isolated contexts and return clean results through object handoffs. The orchestrator stays focused. The context stays clean.

If you're building MCP servers, designing for progressive reveal early makes it much easier to layer in A2A context isolation later. The architecture scales naturally from there.

---

*The working code, interactive walkthrough, and full research citations are available in the [GitHub repo](https://github.com/colinhale1/progressive-reveal-mcp).*

![Research citations](images/diagram-7-research-citations.png)
