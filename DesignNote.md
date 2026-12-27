

# Agent Architecture Design Note
**Project:** TransformTechX — Engineering Change Impact Analysis (ECIA)  
**Track:** B  
**Objective:** Evaluate agent architectures and select an appropriate design for engineering change impact analysis.

## 1. Architecture patterns

### 1. Single agent with tools

**Definition:** One LLM-powered agent uses a set of tools to retrieve information, execute operations and generate a response. It decides which tools to invoke based on the request and available context.

**When to use:** Tasks requiring flexible reasoning, multiple data sources or dynamic tool selection.

**When to avoid:** Workflows requiring strict deterministic decisions, guaranteed execution paths or highly predictable results.

**Public example:** Anthropic documents a single-agent research assistant that uses web search and SQL tools through MCP to investigate external trends and internal company data.

[Reference: Anthropic — Single-agent research agent](https://claude.com/resources/guides/building-effective-ai-agents/common-architecture-patterns)

### 2. Fixed workflow architecture

**Definition:** A predefined sequence of operations where each stage has a specific responsibility. Execution follows defined transitions rather than allowing an LLM to decide the entire workflow.

**When to use:** Repeatable processes, compliance checks, data pipelines and tasks requiring traceability and predictable execution.

**When to avoid:** Open-ended problems where the next action cannot be determined in advance or where extensive dynamic exploration is required.

**Public example:** Anthropic describes a sequential data science workflow involving scoping, data engineering, analysis and review before delivering insights.

[Reference: Anthropic — Sequential workflows](https://claude.com/resources/guides/building-effective-ai-agents/common-architecture-patterns)

### 3. Router architecture

**Definition:** A router classifies an incoming request and directs it to the appropriate specialized agent or processing path. The router generally handles task selection rather than coordinating every subsequent operation.

**When to use:** Applications with clearly distinguishable request categories, such as customer support, technical support and order management.

**When to avoid:** When most requests require the same processing pipeline or when classification is ambiguous and unreliable.

**Public example:** OpenAI's Agents SDK documentation demonstrates a triage agent that routes customer requests to specialized technical support, sales or order management agents.

[Reference: OpenAI — Agent handoffs and routing](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-agents/)

### 4. Orchestrator with worker agents

**Definition:** A central orchestrator decomposes a complex task into smaller subtasks, delegates them to specialized worker agents and combines their outputs into a final result.

**When to use:** Complex tasks involving multiple domains, independent investigations or specialized expertise.

**When to avoid:** Simple workflows where multiple agents introduce unnecessary coordination, token consumption, latency and debugging complexity.

**Public example:** OpenAI documents a manager pattern in which a central agent invokes specialized translation agents and combines their results. Anthropic also describes a hierarchical marketing workflow with research, creative design, copywriting and media planning agents.

[Reference: OpenAI — Manager pattern](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-agents/)

### 5. Human approval architecture

**Definition:** The system performs automated processing but pauses at predefined checkpoints until an authorized human reviews and approves, rejects or modifies the proposed result.

**When to use:** Safety-sensitive operations, financial approvals, compliance processes and engineering decisions requiring accountable human judgment.

**When to avoid:** Low-risk, fully automated tasks where human intervention adds unnecessary delays.

**Public example:** Google Cloud documents a human-in-the-loop workflow in which an AI system identifies and redacts sensitive information, then pauses for a compliance officer to validate and approve the output.

[Reference: Google Cloud — Human-in-the-loop pattern](https://docs.cloud.google.com/architecture/choose-design-pattern-agentic-ai-system)

## 2. Model Context Protocol (MCP)

Model Context Protocol is an open standard that provides a common way for AI applications to connect to external tools and data sources.

It follows a client-server architecture:

- **MCP Host:** The AI application coordinating connections.
- **MCP Client:** Connects the host to an MCP server.
- **MCP Server:** Exposes capabilities to the AI application.

MCP servers can expose three core primitives:

- **Tools:** Executable operations, such as querying a database or calling an API.
- **Resources:** Contextual information, such as documents, database records and files.
- **Prompts:** Reusable instruction templates.

For TransformTechX, an MCP server could expose tools to retrieve BOM records, query component relationships, execute impact analysis and retrieve engineering documents. This would allow compatible AI applications to access these capabilities through a standardized interface.

**Reference:** [Official Model Context Protocol documentation](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)

## 3. Recommended architecture for ECIA

The recommended approach is a **fixed workflow combining deterministic processing, AI explanations and human approval**.

Engineering change impact analysis involves identifying which assemblies use a component, which products contain those assemblies, and which tests and documents may require updates. These relationships are represented by structured records and predefined business rules.

Allowing a free-acting LLM to independently determine the impact scope could introduce inconsistent results, unsupported relationships and difficult-to-audit decisions.

The proposed workflow is:

1. **Change request ingestion:** Receive the component ID, change type and change description.
2. **Deterministic impact analysis:** Traverse BOM and lineage relationships using predefined rules to identify affected assemblies, products, tests and documents.
3. **Evidence collection:** Retrieve supporting record IDs and relationships for every impacted item.
4. **AI explanation generation:** Generate concise explanations for each impacted item using the deterministic results and supporting evidence.
5. **Engineering suggestions:** Generate advisory recommendations based on the impact report.
6. **Human review:** An authorized engineer reviews the impact results, explanations and recommendations before approving any engineering action.
7. **Report generation:** Save the final report with its supporting evidence and review status.

### Why this architecture?

- **Reliability:** Deterministic rules handle impact identification.
- **Traceability:** Every impacted item can reference supporting records.
- **Controlled AI usage:** LLMs explain results and suggest actions without controlling the impact calculation.
- **Human accountability:** Engineering decisions remain with authorized engineers.
- **Cost efficiency:** AI calls are reserved for tasks where language understanding and explanation add value.

The proposed system is therefore a hybrid architecture: deterministic workflow orchestration, AI-assisted explanations and human approval.

