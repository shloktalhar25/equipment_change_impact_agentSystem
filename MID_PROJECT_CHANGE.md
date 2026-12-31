
# Mid-Project Change Note

Midway through the POC, our audit of the initial 15-request benchmark and AI explanation layer revealed practical gaps in reliability, validation, and integration. We expanded the implementation in the following areas:

1. **Unvalidated edge cases:** The original 15 requests had no broken foreign keys, unused parts, or cyclic assemblies. We added a separate 18-request adversarial **Benchmark v2** (`data/benchmark_v2/`), which exposed 3 unhandled `KeyError` crashes (`CR-112`–`CR-114`). We fixed these in `bom_traversal.py` and `lineage.py` by handling missing references and emitting `data_quality_warnings` rather than crashing or inventing records.

2. **Generic AI explanations and high token cost:** Early explanations omitted record IDs and used 18 batches, consuming 41,331 tokens on `CR-001`. We updated `explanation_agent.py` with stricter ID and evidence grounding, compact batch context (`batch_size=8`), and deterministic `[request_id]` enrichment. The optimized run used 22,329 tokens, a 45.98% reduction in total tokens for item explanations.

3. **Auditability and explicit change capture:** We added explicit Existing-vs-Proposed change-request validation (`POST /api/reports/analyze`), an annotated dependency flow diagram, and per-item engineer approval with an application-level append-only audit history. We also added dedicated PDF report export.

4. **Alternative agent architecture — Design 2:** In addition to the fixed deterministic workflow, we implemented a free-acting LLM agent that dynamically selects tools such as `get_bom`, `get_parents`, `find_tests`, and `find_documents`. It was evaluated against the same 15 requests. It completed 9 requests, errored on 6, and achieved 5 exact matches out of 15. This comparison helped demonstrate the reliability trade-off between flexible agent-driven execution and deterministic impact calculation.

5. **MCP integration:** We implemented an MCP server to expose the engineering impact-analysis functionality to an external AI application. This extended the POC beyond its standalone frontend and API, making the impact-analysis capability accessible through an MCP-compatible client.

All deterministic impact rules and original Benchmark v1 files were preserved unchanged. The additional work strengthened edge-case handling, evidence traceability, approval workflows, and external agent integration without replacing the deterministic engine at the core of the system.
