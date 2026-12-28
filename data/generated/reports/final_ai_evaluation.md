# Final AI Evaluation Report — TransformTechX ECIA POC

**Target Case:** `CR-001` (`COMP-001` / `C-1001` → `C-0018`, `replace_part`, `52` affected items)  
**Model:** Groq (`openai/gpt-oss-120b`)  

---

## 1. Existing Explanation Quality Assessment

Auditing the original saved reports (`CR-001.json` prior to prompt updates and `CR-011.json`) showed that earlier item explanations were generic boilerplate that omitted record IDs, names, and change-request specifics because the original prompt forbade record IDs in `reason`.

After updating `prepare_item_explanation_context`, `ITEM_EXPLANATION_PROMPT`, and `validate_item_explanations`, an audit of all `52` `CR-001` explanations confirmed:
- `52/52` identify their own `record_id` and name/title in `reason`.
- `52/52` cite valid `source_id` values from `evidence` inside both `cited_source_ids` and `reason` (`0` hallucinated IDs).
- Direct assemblies (`A-003`..`A-017`) cite their exact `BOM-*` line, parent assemblies (`A-001`..`A-015`) cite their affected child assemblies, and products (`P-001`..`P-003`) cite their constituent affected assemblies.
- On the optimized 7-batch run, `45/52` explanations explicitly included `CR-001` in `reason`, while `7/52` (`A-008`, `DOC-015`, `DOC-019`, `DOC-022`, `DOC-008`, `DOC-023`, `DOC-013`) described the `C-1001` → `C-0018` replacement without repeating the `CR-001` string.

---

## 2. Examples of Generic vs. Improved Explanations (`CR-001`)

- **Direct Assembly (`A-003`):**
  - *Generic (earlier):* `"This assembly is directly affected because its bill of materials includes the component being replaced."`
  - *Improved (measured):* `"Assembly A-003 (Spectrometer PCB 1-1) is directly affected because BOM line BOM-0014 lists component COMP-001 (C-1001) at ref designator C3 (quantity 2). Change request CR-001 proposes replacing C-1001 with C-0018, so BOM-0014 requires engineering review."` (`cited_source_ids: ["BOM-0014"]`)
- **Parent Assembly (`A-008`):**
  - *Generic (earlier):* `"This parent assembly is indirectly affected because its child assemblies incorporate the component that is being replaced."`
  - *Improved (measured):* `"Assembly A-008 (Chromatography Analyzer Module 1) is indirectly affected because it contains child assemblies A-009 (Chromatography Analyzer PCB 1-1) and A-010 (Chromatography Analyzer PCB 1-2), both directly impacted by the C-1001 to C-0018 replacement. The parent‑child links are recorded by assembly sources A-009 and A-010, so A-008 requires review of its integration with the updated children."` (`cited_source_ids: ["A-009", "A-010"]`)
- **Product (`P-001`):**
  - *Generic (earlier):* `"The product is affected because its constituent assemblies include the component being replaced."`
  - *Improved (measured):* `"Product P-001 (Spectrometer) is indirectly affected because it comprises assemblies A-003, A-004, A-002 and A-001, all of which are directly or indirectly impacted by the replacement of C-1001 with C-0018 in CR-001. Engineering must assess product‑level implications."` (`cited_source_ids: ["A-003", "A-004", "A-002", "A-001"]`)

---

## 3. Context Optimization Approach

Inspection of `prepare_item_explanation_context` and `generate_item_explanations` identified two sources of unnecessary token overhead:
1. **Small batching (`batch_size=3`, `18` calls):** System prompt (`ITEM_EXPLANATION_PROMPT`), user instructions, and `change_request` metadata were re-sent `18` times.
2. **Redundant per-item fields:** `record_details` duplicated `record_id`, included empty strings (`""`), and repeated `affected_assemblies` on products alongside identical assembly entries in `evidence`; `evidence` entries also repeated `component_id` and item `assembly_id`/`product_id`.

**Implemented Optimization (`_compact_batch_context` + `batch_size=8`):**
- Added `_compact_batch_context` in `src/agent/explanation_agent.py` to strip empty fields, duplicate `record_id` keys, and redundant `component_id`/`assembly_id`/`product_id` duplicates inside `evidence` while **preserving all `source_id`, `source_type`, `relationship`, `child_assembly_id`, `child_assembly_name`, `ref_designator`, `quantity`, and `component_class` fields**.
- Serialized batch payloads compactly (`separators=(",", ":")`) and increased `batch_size` from `3` to `8` (`max_completion_tokens=3200`).
- **Measured payload size:** Full context JSON `23,740` chars → Compact context JSON `19,337` chars (**-18.55%**).

---

## 4. Before-and-After Token Measurements (`CR-001`, `52` Items)

| Metric | Baseline (Saved `CR-001.json`, `batch_size=3`) | Optimized (Measured, `batch_size=8` + Compact Context) | Change |
| :--- | ---: | ---: | ---: |
| **Overall Explanation Tokens** | `1,326` (`712` prompt / `614` comp.) | `1,473` (`712` prompt / `761` comp.) | `+11.09%` (variance) |
| **Item Prompt Tokens** | `26,342` | `12,229` | **-53.58%** |
| **Item Completion Tokens** | `14,989` | `10,100` | **-32.62%** |
| **Item Total Tokens** | `41,331` | `22,329` | **-45.98%** |
| **Avg. Tokens per Item** | `794.8` | `429.4` | **-45.98%** |
| **Engineering Suggestions** | Not recorded (`{}`) | Not re-run | N/A |

---

## 5. Model Call Counts and Execution Time

- **Baseline (`batch_size=3`, `15s` inter-batch sleep):** `18` batches (`17 × 15s = 255s` in sleep alone, plus API call latency).
- **Optimized (`batch_size=8`, `8s` inter-batch sleep):** `7` batches (**-61.11%** fewer base calls), **`125.86s`** total item-explanation wall-clock time (`0` rate-limit retries needed); overall explanation took **`1.86s`**.

---

## 6. Rate-Limit & Reliability Observations

- **Observed issue during earlier testing:** On Groq's `on_demand` tier (`100` RPD limit for `openai/gpt-oss-120b`), `18`-batch runs exhausted daily request quota and raised `429 RateLimitError` without retry/backoff.
- **Improvements implemented (`src/agent/explanation_agent.py`):**
  - `_call_groq_with_rate_limit_retry`: Bounded exponential backoff (respecting `Retry-After`, max `45s`) on transient `429` errors while failing fast on exhausted daily RPD quota.
  - `_explain_batch_with_recovery`: Validates each item individually so valid explanations in a batch are kept, and only missing/failed items are retried (up to 2 retries) without regenerating successful items.

---

## 7. Remaining AI Limitations

1. **Daily RPD / TPM sensitivity:** Even at `7` batches per CR, generating item explanations for all `15` CRs sequentially (~`105` item calls + `15` overall calls) would still exceed a `100` RPD free-tier quota.
2. **Minor prompt-adherence variance:** `7/52` items omitted the literal `CR-001` string while still citing the changed component and `source_id`.
3. **Advisory only:** AI outputs cannot verify electrical/mechanical compatibility or approve changes; human engineer review remains mandatory.

---

## 8. Recommendations for Production

1. **Use a dedicated/paid LLM tier** with higher RPM/RPD limits and run per-item explanation batches asynchronously in background workers.
2. **Cache per-item explanations** by `(request_id, record_type, record_id, evidence_hash)` so partial failures or re-runs never re-bill unchanged items.
3. **Enforce `request_id` in `validate_item_explanations`** if strict auditor formatting requires the CR ID in every single row's prose.
4. **Track token usage and latency** across all three AI endpoints (`explanation`, `item_explanations`, `engineering_suggestions`) in structured telemetry.
