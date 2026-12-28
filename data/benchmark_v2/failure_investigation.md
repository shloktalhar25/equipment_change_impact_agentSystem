# Benchmark v2 — Failure Investigation Report

This investigation audits `data/benchmark_v2/evaluation_results_v2.json` without modifying `src/engine/`, `data/generated/`, or `answer_key/`.

---

## 1. Per-Request Outcomes & Missing Record IDs

All `18` requests in `data/benchmark_v2/change_requests.csv` have an explicit expected outcome in `data/benchmark_v2/expected_results.json` (`16` with `expected_status = "ok"` and `2` with `expected_status = "validation_error"`).

| Request | Scenario | Expected Status | Actual Status | Missed IDs (`FN`) | Unexpected IDs (`FP`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `CR-101` | Unused `relay` (0 impacts) | `ok` | `ok` | `[]` | `[]` |
| `CR-102` | Unused `capacitor` (class-only) | `ok` | `ok` | `[]` | `[]` |
| `CR-103` | Duplicate BOM refs + 4-level hierarchy | `ok` | `ok` | `[]` | `[]` |
| `CR-104` | Multi-child parent (`A-024`, `A-025` → `A-023`) | `ok` | `ok` | `[]` | `[]` |
| `CR-105` | Mixed direct + parent (`A-022` & `A-023`) | `ok` | `ok` | `[]` | `[]` |
| `CR-106` | Shared component across 3 products | `ok` | `ok` | `[]` | `[]` |
| `CR-107` | `remove_part` on 4-level leaf | `ok` | `ok` | `[]` | `[]` |
| `CR-108` | `new_supplier_same_spec` (`sensor`) | `ok` | `ok` | `[]` | `[]` |
| `CR-109` | `new_supplier_same_spec` (no qual docs) | `ok` | `ok` | `[]` | `[]` |
| `CR-110` | `new_supplier_same_spec` (class qual doc) | `ok` | `ok` | `[]` | `[]` |
| `CR-111` | Orphaned test/doc (`A-999`) | `ok` | `ok` | `[]` | `[]` |
| **`CR-112`** | **Dangling `parent_assembly_id` (`A-029` → `A-999`)** | `ok` | **`runtime_crash`** | **`A-029`, `P-005`, `DOC-030`, `DOC-031`** | `[]` |
| **`CR-113`** | **Dangling `product_id` (`A-030` → `P-999`)** | `ok` | **`runtime_crash`** | **`A-030`, `DOC-030`, `DOC-031`** | `[]` |
| **`CR-114`** | **Dangling BOM `assembly_id` (`BOM-0175` → `A-998`)** | `ok` | **`runtime_crash`** | **`DOC-030`, `DOC-031`** | `[]` |
| `CR-115` | Cyclic parent-child (`A-031` ↔ `A-032`) | `ok` | `ok` | `[]` | `[]` |
| `CR-116` | Unknown `component_id` (`COMP-999`) | `validation_error` | `validation_error` | — | — |
| `CR-117` | Unsupported `change_type` (`obsolete_part`) | `validation_error` | `validation_error` | — | — |
| `CR-118` | Obsolete component (`COMP-166`) | `ok` | `ok` | `[]` | `[]` |

**Why every missed record was missed:**  
All `9` false negatives (`2` assemblies: `A-029`, `A-030`; `1` product: `P-005`; `6` documents: `DOC-030` and `DOC-031` × 3 requests) occurred because `CR-112`, `CR-113`, and `CR-114` raised unhandled `KeyError` exceptions inside `src/engine/lineage.py` before `analyze_change` could return any results (`impact = None`). Notably, `DOC-030` (*Supplier Qualification 30*) and `DOC-031` (*Assembly Instruction 31*) are `resistor`-class documents (`linked_component_class = "resistor"`), and `COMP-162`, `COMP-163`, and `COMP-164` are all `resistor` components, so those class-linked documents were also lost when the engine crashed.

---

## 2. Individual Investigation of `CR-112`, `CR-113`, and `CR-114`

### `CR-112` (`COMP-162` on `A-029`, `parent_assembly_id = "A-999"`)
- **Code path:** `find_directly_affected_assemblies` succeeds for `A-029`. Next, `find_parent_assemblies` (`src/engine/bom_traversal.py`, lines 73–99) reads `parent_id = assembly["parent_assembly_id"]` (`"A-999"`) and inserts `"A-999"` into `all_affected` **without checking** whether `parent_id` exists in `data["assembly_lookup"]`. When `find_affected_products` (`src/engine/lineage.py`, line 14) executes `assembly = data["assembly_lookup"][assembly_id]`, it raises **`KeyError: 'A-999'`**.
- **Classification:** **Both a data validation problem and an engine limitation** — the CSV has a broken foreign key (`A-999`), and the engine lacks defensive lookup guards or referential-integrity validation.

### `CR-113` (`COMP-163` on `A-030`, `product_id = "P-999"`)
- **Code path:** `find_directly_affected_assemblies` and `find_parent_assemblies` succeed and return `A-030`. Next, `find_affected_products` (`src/engine/lineage.py`, line 18) reads `product_id = assembly["product_id"]` (`"P-999"`) and executes `product = data["product_lookup"][product_id]` **without checking** whether `product_id` exists in `data["product_lookup"]`, raising **`KeyError: 'P-999'`**.
- **Classification:** **Both a data validation problem and an engine limitation** — `A-030` has an invalid `product_id`, and `lineage.py` performs an unguarded dictionary lookup.

### `CR-114` (`COMP-164` on `BOM-0175`, `assembly_id = "A-998"`)
- **Code path:** `find_directly_affected_assemblies` (`src/engine/bom_traversal.py`, lines 12–34) iterates `data["bom_by_component"][component_id]` and adds `line["assembly_id"]` (`"A-998"`) to `affected` **without checking** whether `assembly_id` exists in `data["assembly_lookup"]`. `find_parent_assemblies` silently skips it via `.get("A-998")`, and then `find_affected_products` (`src/engine/lineage.py`, line 14) executes `data["assembly_lookup"]["A-998"]`, raising **`KeyError: 'A-998'`**.
- **Classification:** **Both a data validation problem and an engine limitation** — `bom_lines.csv` contains a dangling `assembly_id`, and `bom_traversal.py` / `lineage.py` fail to validate or skip unknown assemblies.

---

## 3. Resolving the `2` vs. `3` Discrepancy & Reliability Reporting

- **`2` expected `validation_error` requests (`CR-116`, `CR-117`):** Intentionally invalid request inputs (unknown `component_id = COMP-999` and unsupported `change_type = obsolete_part`). `impact_engine.py` explicitly validates both and raises `ValueError`, matching `expected_status == "validation_error"` (`2/2`).
- **`3` crashing requests (`CR-112`, `CR-113`, `CR-114`):** Valid change requests (`expected_status == "ok"`) that hit **broken dataset foreign keys** (`A-999`, `P-999`, `A-998`) and caused unhandled `KeyError` crashes (`actual_status == "runtime_crash"`).
- **Metric design recommendation:** Keep `validation_error` requests (`CR-116`, `CR-117`) excluded from TP/FP/FN precision/recall (since they have no expected impact sets), and report a **separate Reliability & Validation summary** alongside precision/recall:
  - Overall request status match: **15/18 (83.33%)**
  - Input validation accuracy (`CR-116`, `CR-117`): **2/2 (100.00%)**
  - Unhandled crash rate on `ok` requests (`CR-112`–`CR-114`): **3/16 (18.75%)**

---

## 4. Independence & Metric Verification

- **Expected-results generator independence:** Verified `scripts/generate_benchmark_v2_expected.py` imports only `csv`, `json`, and `pathlib.Path`. It does not import or call any function from `src/engine/`.
- **Metric verification (`scripts/evaluate_benchmark_v2.py`):** Verified all precision, recall, and F1 values match `TP / (TP + FP)`, `TP / (TP + FN)`, and `2 * P * R / (P + R)`:
  - `assemblies`: `TP=35, FP=0, FN=2` → `P=100.00%`, `R=35/37=94.59%`, `F1=97.22%`
  - `products`: `TP=13, FP=0, FN=1` → `P=100.00%`, `R=13/14=92.86%`, `F1=96.30%`
  - `tests`: `TP=29, FP=0, FN=0` → `P=100.00%`, `R=29/29=100.00%`, `F1=100.00%`
  - `documents`: `TP=32, FP=0, FN=6` → `P=100.00%`, `R=32/38=84.21%`, `F1=91.43%`

---

## 5. Recommended Corrections (For Future Implementation)

1. **Dataset referential-integrity validation in `src/engine/data_loader.py` (or a pre-flight validator):** Check that every `bom_lines.assembly_id` and non-empty `assemblies.parent_assembly_id` exists in `assembly_lookup`, and every `assemblies.product_id` exists in `product_lookup` (either raising a clear `ValueError` at load time or logging warnings).
2. **Defensive lookup guards in `bom_traversal.py` and `lineage.py`:** If graceful degradation is desired instead of failing fast on partial data, guard `assembly_lookup` and `product_lookup` with `.get(...)` and record a structured warning rather than raising an unhandled `KeyError`.
3. **Separate reliability metrics in `scripts/evaluate_benchmark_v2.py`:** Print `status_match` (`15/18`) and `unhandled_crash_rate` (`3/16`) explicitly alongside category precision/recall/F1.
