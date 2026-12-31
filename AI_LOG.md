
# AI_LOG.md — AI Tools Used & Observed Failures

## Tools Used

- **LLM Provider / Model:** Groq API (`openai/gpt-oss-120b`) for overall summaries, per-item explanations, engineering suggestions, and the Design 2 free-acting agent evaluation.
- **Coding / Agentic Assistants:** Antigravity / Cursor for implementation, refactoring, debugging, and test authoring.
- **Agent Tooling:** Design 2 used an LLM-driven tool-calling workflow with access to `get_bom`, `get_parents`, `find_tests`, and `find_documents`.
- **MCP Integration:** Implemented an MCP server to expose the engineering impact-analysis functionality to an external AI application.

---

## Times the AI Was Wrong & How We Caught It

### 1. Free-Acting Agent Called a Nonexistent Tool (`CR-001`, Design 2)

- **What happened:** In `scripts/evaluate_design2_agent.py`, the LLM attempted to call a nonexistent tool named `"JSON"` instead of returning a JSON response, causing a `400 tool_use_failed` error.
- **How we caught it:** Automated evaluation logged the raw Groq API error in `data/generated/design2_evaluation.json`.

### 2. ID-Copying Hallucinations & Dropped Leading Zeros (`CR-005`, `CR-007`, Design 2)

- **What happened:** Even after calling the deterministic tools, the Design 2 LLM returned `"DOC-21"` instead of `"DOC-021"` (`CR-005`) and `"TEST-19"` instead of `"TEST-019"` (`CR-007`). It also omitted all 5 expected documents for `CR-002`.
- **How we caught it:** Set-based ID comparison (`calculate_metrics`) against `answer_key/answer_key.json` flagged the exact `missed_ids` and `unexpected_ids`.

### 3. AI Cited Unsupported IDs Outside Item Context (`TEST-003`, Design 1 Explanations)

- **What happened:** During `CR-001` item explanation generation, the LLM cited `A-010` in `TEST-003`'s explanation even though `TEST-003` only applies to `A-008`. In another batch, it omitted `cited_source_ids` for `A-007`.
- **How we caught it:** `validate_item_explanations` in `src/agent/explanation_agent.py` rejected IDs not present in the item's own `record_details`, `evidence`, or `change_request`, and triggered targeted per-item retries.

### 4. AI Omitted Parent Change Request ID (`CR-001`, 7/52 Items)

- **What happened:** In the 7-batch optimized `CR-001` run, 7 of 52 item explanations (`A-008`, `DOC-015`, `DOC-019`, `DOC-022`, `DOC-008`, `DOC-023`, `DOC-013`) omitted the literal `CR-001` string.
- **How we caught it:** A post-run Python audit script (`missing_cr` check) identified the omissions. This was fixed deterministically in `validate_item_explanations` by prepending `[request_id]`, without spending additional LLM tokens.

---

## Key Evaluation Observations

- **Design 1 — Fixed Workflow:** The deterministic impact engine produced exact results against the synthetic benchmark answer keys. The LLM was used for explanations and suggestions, not to determine the underlying impact set.
- **Design 2 — Free-Acting Agent:** The LLM selected and called tools dynamically. On the 15-request evaluation, 9 requests completed and 6 errored; 5 of 15 achieved exact matches. Tool-call errors, ID-formatting mistakes, and missing results demonstrated the reliability risks of delegating impact-result assembly to the LLM.
- **MCP Server:** The impact-analysis functionality was also exposed through an MCP server so an external AI application could invoke it. This provides an integration interface; it does not make the LLM responsible for the deterministic impact calculation.

## Lessons Learned

1. LLM-generated identifiers and impact lists should not be treated as authoritative without deterministic validation.
2. Tool-calling agents can be useful for flexible exploration, but their execution and output need strict validation.
3. Deterministic rules are better suited to the core impact calculation where complete recall and traceable evidence are required.
4. AI explanations should be grounded in the specific source records available for each impacted item.
5. Human approval remains necessary before an engineering change is accepted.
