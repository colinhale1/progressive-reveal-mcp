# References

Research and documentation supporting the architectural patterns demonstrated in this project.

---

## Context Noise Degrades Agent Output

### 1. Lost in the Middle: How Language Models Use Long Contexts
**Authors:** Liu et al. (Stanford, UC Berkeley)
**Published:** TACL 2024
**URL:** https://arxiv.org/abs/2307.03172

LLMs perform best when relevant information is at the beginning or end of the input context. Performance degrades significantly when relevant information is buried in the middle — even for models explicitly designed for long contexts. This means position within the context window matters as much as whether the information is present at all.

**Relevance:** If an agent's context is full of intermediate tool calls, validation retries, and discovery noise from direct tool use, the information the agent actually needs to reason about gets buried. A sub-agent pattern keeps the orchestrator's context clean — relevant information stays at the surface.

---

### 2. Context Length Alone Hurts LLM Performance Despite Perfect Retrieval
**Published:** EMNLP 2025 Findings
**URL:** https://arxiv.org/abs/2510.05381

Even when models can perfectly retrieve all relevant information, performance degrades 13.9%–85% as input length increases within claimed context limits. This happens even when irrelevant tokens are replaced with whitespace or masked entirely. Sheer length alone degrades output quality.

**Relevance:** Every tool definition loaded into an agent's context that isn't needed for the current task contributes to length-based degradation. Protocol-driven discovery (loading only the tools needed for a specific task) directly mitigates this.

---

### 3. Context Rot
**Authors:** Chroma Research
**URL:** https://www.trychroma.com/research/context-rot

Across 18 LLMs, performance grows increasingly unreliable as input length grows. Even single distractors reduce accuracy. Models paradoxically perform better with randomly shuffled content than logically coherent text, suggesting structural patterns in irrelevant context actively interfere with attention. Unlike humans, LLMs weight all context equally — they cannot selectively filter noise.

**Relevance:** An agent that calls 8 separate tools directly accumulates 8 tool responses in its context — including data it may not need. The progressive reveal pattern gives the agent a summary first, then only the detail it actually requests. Less noise, better output.

---

### 4. Measuring Context Pollution in Agentic Systems
**Author:** Kurtis Kemple
**URL:** https://kurtiskemple.com/blog/measuring-context-pollution/

Defines context pollution as the semantic distance between original intent and current working context (CP = 1 - cosine similarity). At CP > 0.25, significant degradation is expected. At CP > 0.45, re-anchoring is required. The key insight: unlike humans, LLMs weight all context equally without the ability to filter irrelevant information.

**Relevance:** Provides a measurable framework for why context isolation matters. A focused sub-agent with a single MCP server maintains low context pollution. An orchestrator that directly manages all tool calls accumulates pollution with every intermediate step.

---

## Tool Count and Agent Performance

### 5. Writing Tools for Agents
**Author:** Anthropic (Engineering Blog)
**URL:** https://www.anthropic.com/engineering/writing-tools-for-agents

"More tools don't always lead to better outcomes." A 58-tool MCP setup consumed approximately 55,000 tokens before any conversation began. Anthropic's recommended mitigation — on-demand tool discovery via Tool Search — reduced token usage by 85%. The guidance: build fewer, more thoughtful tools targeting specific high-impact workflows. Consolidate related operations into single tools rather than splitting them.

**Relevance:** Directly supports the progressive reveal approach — one `get_demographics` tool with detail levels rather than 8 separate tools. Also supports the sub-agent pattern: a focused sub-agent connects to a small, domain-specific MCP server rather than loading all tools into one context.

---

### 6. Advanced Tool Use
**Author:** Anthropic (Engineering Blog)
**URL:** https://www.anthropic.com/engineering/advanced-tool-use

When tools overlap or lack clear purpose, agents become confused about tool selection. Consolidating related operations and using clear, distinct tool boundaries improves agent reliability. Tool definitions should be precise and non-overlapping.

**Relevance:** Splitting demographics into `get_population`, `get_income`, `get_housing` creates overlapping tools (all take an address, all return demographic data). A single progressive tool with detail categories eliminates this confusion.

---

### 7. OpenAI Function Calling Guide
**Author:** OpenAI
**URL:** https://developers.openai.com/api/docs/guides/function-calling

"Aim for fewer than 20 functions available at the start of a turn at any one time." More tools increases the chance of wrong selection, increases latency, and reduces reasoning depth. For large tool sets, deferred loading is recommended.

**Relevance:** Independent confirmation from a different model provider. The tool count problem is not specific to Claude — it's a fundamental constraint of how LLMs process tool definitions. Both Anthropic and OpenAI converged on the same guidance independently.

---

## Protocol Specifications

### 8. Model Context Protocol (MCP) Specification
**Author:** Anthropic (Open Standard)
**URL:** https://modelcontextprotocol.io
**Spec:** https://modelcontextprotocol.io/specification/2025-11-25
**GitHub:** https://github.com/modelcontextprotocol/modelcontextprotocol

The open protocol for connecting LLM applications to external data sources and tools via a standardized interface. Defines tool discovery, schema-based validation, and structured error handling as protocol-level concerns — not application-level concerns.

**Relevance:** This is the protocol the demo server implements. The progressive reveal pattern, validation gates, and object handoffs are all MCP protocol features.

---

### 9. Google A2A (Agent-to-Agent) Protocol
**Author:** Google
**URL:** https://a2a-protocol.org
**Spec:** https://a2a-protocol.org/latest/specification/
**GitHub:** https://github.com/a2aproject/A2A

Enables communication between opaque AI agent systems through Agent Cards (capability discovery), structured task negotiation, and secure information exchange. Agents declare contracts and capabilities rather than exposing internal state, keeping each agent's context clean and bounded.

**Relevance:** The orchestrator → sub-agent → MCP server pattern demonstrated in this project uses A2A principles. The sub-agent executes a task opaquely and returns a structured result. The orchestrator never sees the intermediate steps.

---

## Context Management Research

### 10. Smarter Context Management for LLM Agents
**Author:** JetBrains Research
**URL:** https://blog.jetbrains.com/research/2025/12/efficient-context-management/

Research into efficient context management strategies for LLM-based agent systems. Explores techniques for keeping agent context focused and relevant across multi-step tasks.

**Relevance:** Provides additional research context for why the sub-agent isolation pattern improves agent reliability — managing context efficiently is an active area of research, not a solved problem.
