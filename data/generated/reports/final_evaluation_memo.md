# TransformTechX Engineering Change Impact Analysis (ECIA) POC — Final Evaluation Memo

**Date:** December 27, 2026  
**Scope:** Deterministic Impact Engine, AI Explanation Layer, Benchmark Audits (v1 & v2), and Engineer Approval Workflow  

---

## 1. Executive Summary

Engineering changes to a single component can propagate across bills of materials (BOMs), parent assemblies, finished products, qualification tests, and controlled technical documents. Manual impact tracing is slow and error-prone, while pure LLM approaches risk hallucinating affected records or missing downstream dependencies.

The TransformTechX ECIA Proof of Concept (POC) addresses this by separating **deterministic impact calculation** from **evidence-backed AI explanation** and **mandatory human sign-off**. The POC successfully demonstrates:
- Sub-millisecond deterministic impact traversal across components, BOMs, multi-level assemblies, products, tests, and documents (`0.000036s` average across 15 requests).
- Specific, source-cited AI explanations constrained by schema and ID-grounding validators.
- Hardened handling of broken/missing dataset references without silent data fabrication.
- An end-to-end FastAPI + web UI workflow with per-item engineer approval, rejection, and an append-only audit trail.

---

## 2. Architecture

- **Deterministic Impact Engine (`src/engine/`):** `impact_engine.py` (`analyze_change`) orchestrates `bom_traversal.py`, `lineage.py`, `test_impact.py`, and `document_impact.py` over indexed CSV datasets loaded by `data_loader.py`. It supports `replace_part`, `remove_part`, and `new_supplier_same_spec` while preserving `evidence` records for every impacted entity.
- **BOM & Lineage Traversal:** `find_directly_affected_assemblies` maps component usage via `bom_lines.csv`; `find_parent_assemblies` traverses upward through `parent_assembly_id` with cycle protection; `find_affected_products` maps assemblies to `products.csv`; `build_lineage_graph` constructs a node-edge graph for visualization.
- **AI Explanation & Suggestion Layer (`src/agent/explanation_agent.py`):** Uses Groq (`openai/gpt-oss-120b` by default) to generate (a) a high-level summary (`generate_explanation`), (b) per-item evidence-backed explanations (`generate_item_explanations`), and (c) advisory recommendations (`generate_engineering_suggestions`). Validators reject hallucinated IDs, missing citations, and unsupported claims. AI outputs are strictly advisory and never approve changes.
- **FastAPI Backend & Frontend (`src/api/`, `frontend/`):** `main.py` exposes report generation, PDF export (`pdf_generator.py`), lineage graph, AI suggestions, and approval endpoints, persisting reports as JSON in `data/generated/reports/`. The vanilla JS/HTML/CSS frontend renders summary cards, per-item tables with AI explanations and cited source IDs, an interactive Cytoscape.js lineage graph, suggestions, and an Approvals tab.
- **Engineer Approval & Audit Trail (`src/api/approvals.py`):** Initializes every impact item to `Pending`, requires a non-empty `engineer_name` for `Approved` or `Rejected` decisions, appends every state transition to an immutable `history` log, and exposes an `eligible` endpoint returning only `Approved` items.

---

## 3. Evaluation Results

Both benchmarks measure deterministic engine accuracy against synthetic expected-results datasets. **These results validate rule consistency on synthetic data and do not establish real-world engineering accuracy.**

### Benchmark v1 (`data/generated/` — 15 Change Requests, 60 Category Comparisons)
- **Assemblies:** `TP=80, FP=0, FN=0` — **100.00%** Precision, **100.00%** Recall, **100.00%** F1 (`15/15` exact matches; `80/80` `impact_type` and evidence matches after fixing `generate_answer_key.py` multi-child parent evidence).
- **Products:** `TP=24, FP=0, FN=0` — **100.00%** Precision, **100.00%** Recall, **100.00%** F1 (`15/15` exact matches; `24/24` evidence matches).
- **Tests:** `TP=110, FP=0, FN=0` — **100.00%** Precision, **100.00%** Recall, **100.00%** F1 (`15/15` exact matches; `110/110` evidence matches).
- **Documents:** `TP=98, FP=0, FN=0` — **100.00%** Precision, **100.00%** Recall, **100.00%** F1 (`15/15` exact matches; `98/98` evidence matches).

### Benchmark v2 (`data/benchmark_v2/` — 18 Edge-Case & Adversarial Requests)
Includes unused components, duplicate BOM references, 4-level hierarchies, multi-child parents, cyclic parent-child links, `new_supplier_same_spec` variations, `2` expected validation errors (`CR-116`, `CR-117`), and `3` broken-reference cases (`CR-112`–`CR-114`).
- **Status & Validation Reliability:** **18/18** status matches (`16/16` `"ok"`, `2/2` `"validation_error"`, `0` runtime crashes).
- **Assemblies (`16` requests):** `TP=37, FP=0, FN=0` — **100.00%** P/R/F1 (`16/16` exact matches; `37/37` `impact_type` & evidence matches).
- **Products (`16` requests):** `TP=14, FP=0, FN=0` — **100.00%** P/R/F1 (`16/16` exact matches; `14/14` evidence matches).
- **Tests (`16` requests):** `TP=29, FP=0, FN=0` — **100.00%** P/R/F1 (`16/16` exact matches; `29/29` evidence matches).
- **Documents (`16` requests):** `TP=38, FP=0, FN=0` — **100.00%** P/R/F1 (`16/16` exact matches; `38/38` evidence matches).
- **Automated Test Suite:** `python -m pytest tests -q` passes **31/31** tests (`0` skipped).

---

## 4. Failure Analysis and Improvements

Initial Benchmark v2 execution exposed **3 unhandled `KeyError` crashes** (`15/18` status matches; `9` missed records):
- **`CR-112`:** Assembly `A-029` referenced nonexistent parent `A-999`; `bom_traversal.py` inserted `A-999` without checking `assembly_lookup`, crashing `lineage.py`.
- **`CR-113`:** Assembly `A-030` referenced nonexistent product `P-999`, crashing `lineage.py` on an unguarded `product_lookup[product_id]` lookup.
- **`CR-114`:** BOM line `BOM-0175` referenced nonexistent assembly `A-998`; `bom_traversal.py` inserted `A-998` without checking `assembly_lookup`, crashing `lineage.py`.

**Improvements Implemented:** Added lookup guards in `bom_traversal.py` and `lineage.py` that skip broken foreign keys without inventing entities, preserve all valid impact records, and emit structured `data_quality_warnings` identifying the missing ID and source record. Added 3 dedicated regression tests in `tests/test_missing_reference_handling.py`, raising Benchmark v2 status reliability from `15/18` to `18/18` and recall to `100.00%`.

---

## 5. Answer-Key Independence

The Benchmark v1 (`answer_key/generate_answer_key.py`) and Benchmark v2 (`scripts/generate_benchmark_v2_expected.py`) generators are standalone scripts with zero imports from `src/engine/`. However, they operate on the same synthetic CSVs and encode the same business-rule assumptions. Accordingly, the expected results are **partially independent** (independent code paths, not expert-curated real-world ground truth).

To verify CSV grounding, an independent manual validation of `CR-001` was performed directly from the 7 source CSVs (`data/generated/reports/CR-001_independent_validation.md`), confirming **52/52** impacted IDs (`12` assemblies, `3` products, `19` tests, `18` documents) with `0` missing and `0` unexpected IDs.

---

## 6. AI Evaluation

Reconciled Groq (`openai/gpt-oss-120b`) measurements for `CR-001` (`52` affected items) across the baseline saved artifact (`data/generated/reports/CR-001.json`, `batch_size=3`) and the optimized controlled run (`measure_ai_cr001.py`, `batch_size=8` + `_compact_batch_context`):

| Metric | Baseline (`CR-001.json`, `18` batches) | Optimized (`measure_ai_cr001.py`, `7` batches) | Change |
| :--- | ---: | ---: | ---: |
| **Overall Explanation** | `1,326` (`712` prompt / `614` comp.) | `1,473` (`712` prompt / `761` comp., `1.86s`) | `+11.09%` |
| **Item Prompt Tokens** | `26,342` | `12,229` | **-53.58%** |
| **Item Completion Tokens** | `14,989` | `10,100` | **-32.62%** |
| **Item Total Tokens** | `41,331` | `22,329` | **-45.98%** |
| **Avg. Tokens / Item** | `794.8` | `429.4` | **-45.98%** |
| **Item Batches (Calls)** | `18` (`>255s` sleep alone) | `7` (`125.86s` total, `0` retries) | **-61.11%** |
| **Engineering Suggestions** | Not recorded (`{}`) | Not re-run | N/A |

**Quality & Reliability Improvements:**
- Upgraded explanations from generic boilerplate to specific, evidence-backed 2–3 sentence explanations citing actual record IDs, names/titles, component replacements, and `evidence` source IDs (`52/52` valid citations, `0` hallucinated IDs).
- Added deterministic `request_id` enrichment in `validate_item_explanations` so every item explanation explicitly identifies its parent change request (addressing `7/52` items that omitted `CR-001` in the 7-batch run) without spending extra LLM tokens.
- Added `_call_groq_with_rate_limit_retry` (bounded backoff on transient `429` errors, fast-fail on exhausted daily RPD) and `_explain_batch_with_recovery` (item-level validation so failed items retry without regenerating valid items).

**Remaining AI Limitations:**
- Groq's `on_demand` free-tier daily limit (`100` RPD on `openai/gpt-oss-120b`) still restricts bulk multi-CR generation.
- AI outputs remain strictly advisory and never constitute engineering approval.

---

## 7. Engineer Approval and Auditability

Every impact item (`assemblies`, `products`, `tests`, `documents`) initializes as `Pending`. Engineers must supply a non-empty `engineer_name` (and optional `comments`) to record `Approved` or `Rejected` via `POST /api/reports/{request_id}/approvals/{record_type}/{record_id}/approve|reject`. Each decision records a UTC timestamp, preserves `source_evidence_ids`, and appends an immutable entry (`history_id`, `previous_status`, `decision`, `engineer_name`, `comments`, `timestamp`) to `approvals.history`. Repeated decisions never overwrite prior history, and `/approvals/eligible` returns strictly `Approved` items.

---

## 8. Production Readiness and Next Steps

While the POC validates the core deterministic, AI-assisted, and auditability patterns, production deployment requires:
1. **Authenticated Identity & RBAC:** Replace the unauthenticated `engineer_name` string with SSO/JWT authentication and role-based authorization.
2. **Database-Backed Audit Trail:** Migrate JSON file persistence to an ACID-compliant database (e.g., PostgreSQL) with append-only audit tables and concurrent-write safety.
3. **Dataset Versioning & Pre-Flight Validation:** Version BOM/assembly snapshots per change request and enforce referential-integrity checks at ingestion.
4. **Expert-Reviewed Real Datasets:** Validate business rules (e.g., `replace_part` vs. `remove_part`, revision effectivity, AMLs) against real PLM data reviewed by domain engineers.
5. **Monitoring, Scalability & Deployment:** Add structured logging, LLM latency/rate-limit monitoring, async background job queues for batched AI explanations, and containerized deployment.
6. **Stretch Goal — MCP / Tool-Use Agent:** Expose the deterministic impact engine and approval/lineage queries as Model Context Protocol (MCP) tools so engineers can interactively query impact chains while keeping deterministic rules as the source of truth.
