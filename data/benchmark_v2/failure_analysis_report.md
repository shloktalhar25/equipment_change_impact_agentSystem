# Benchmark v2 — Evaluation & Failure Analysis Report

**Dataset:** `data/benchmark_v2/` (`18` new change requests: `CR-101`–`CR-118`, extending the synthetic dataset without modifying `data/generated/` or `answer_key/answer_key.json`)  
**Expected Results:** `data/benchmark_v2/expected_results.json` (independently derived from `data/benchmark_v2/*.csv` via `scripts/generate_benchmark_v2_expected.py`)  
**Evaluation Output:** `data/benchmark_v2/evaluation_results_v2.json` (produced by `scripts/evaluate_benchmark_v2.py`)

---

## 1. Aggregate Category Metrics (`16` non-error requests: `CR-101`–`CR-115`, `CR-118`)

*(Note: `CR-116` and `CR-117` are expected `validation_error` cases; both correctly raised `ValueError` in `analyze_change`.)*

| Category | TP | FP | FN | Precision | Recall | F1 Score | Exact Matches | Evidence Matches |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `assemblies` | 35 | 0 | 2 | 100.00% | 94.59% | 97.22% | 14/16 | 35/35 |
| `products` | 13 | 0 | 1 | 100.00% | 92.86% | 96.30% | 15/16 | 13/13 |
| `tests` | 29 | 0 | 0 | 100.00% | 100.00% | 100.00% | 16/16 | 29/29 |
| `documents` | 32 | 0 | 6 | 100.00% | 84.21% | 91.43% | 13/16 | 32/32 |

- **Status matches across all 18 requests:** **15/18** (`CR-112`, `CR-113`, `CR-114` suffered unhandled `KeyError` crashes).
- **Assembly `impact_type` (`direct` vs. `parent`) across matched assemblies:** **35/35** matches (`0` mismatches).

---

## 2. Per-Request Results

| Request | Scenario | Expected Status | Actual Status | Assemblies (TP/FP/FN) | Products (TP/FP/FN) | Tests (TP/FP/FN) | Documents (TP/FP/FN) | Missed IDs |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CR-101` | Unused component (`relay`, 0 impacts) | `ok` | `ok` | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/0 | `[]` |
| `CR-102` | Unused component (`capacitor`, class-only) | `ok` | `ok` | 0/0/0 | 0/0/0 | 1/0/0 | 0/0/0 | `[]` |
| `CR-103` | Duplicate BOM refs + 4-level hierarchy | `ok` | `ok` | 4/0/0 | 1/0/0 | 2/0/0 | 4/0/0 | `[]` |
| `CR-104` | Multi-child parent (`A-024`, `A-025` → `A-023`) | `ok` | `ok` | 5/0/0 | 1/0/0 | 2/0/0 | 2/0/0 | `[]` |
| `CR-105` | Mixed direct + parent (`A-022` & `A-023`) | `ok` | `ok` | 3/0/0 | 1/0/0 | 2/0/0 | 5/0/0 | `[]` |
| `CR-106` | Shared component across 3 products | `ok` | `ok` | 8/0/0 | 3/0/0 | 8/0/0 | 7/0/0 | `[]` |
| `CR-107` | `remove_part` on 4-level leaf (`A-025`) | `ok` | `ok` | 4/0/0 | 1/0/0 | 1/0/0 | 3/0/0 | `[]` |
| `CR-108` | `new_supplier_same_spec` (`sensor`) | `ok` | `ok` | 1/0/0 | 1/0/0 | 2/0/0 | 1/0/0 | `[]` |
| `CR-109` | `new_supplier_same_spec` (no qual docs) | `ok` | `ok` | 2/0/0 | 1/0/0 | 4/0/0 | 0/0/0 | `[]` |
| `CR-110` | `new_supplier_same_spec` (class qual doc) | `ok` | `ok` | 2/0/0 | 1/0/0 | 1/0/0 | 2/0/0 | `[]` |
| `CR-111` | Orphaned test/doc (`A-999`) | `ok` | `ok` | 2/0/0 | 1/0/0 | 3/0/0 | 2/0/0 | `[]` |
| `CR-112` | Dangling `parent_assembly_id` (`A-029` → `A-999`) | `ok` | `runtime_crash` | 0/0/1 | 0/0/1 | 0/0/0 | 0/0/2 | `A-029`, `P-005`, `DOC-030`, `DOC-031` |
| `CR-113` | Dangling `product_id` (`A-030` → `P-999`) | `ok` | `runtime_crash` | 0/0/1 | 0/0/0 | 0/0/0 | 0/0/2 | `A-030`, `DOC-030`, `DOC-031` |
| `CR-114` | Dangling BOM `assembly_id` (`BOM-0175` → `A-998`) | `ok` | `runtime_crash` | 0/0/0 | 0/0/0 | 0/0/0 | 0/0/2 | `DOC-030`, `DOC-031` |
| `CR-115` | Cyclic parent-child (`A-031` ↔ `A-032`) | `ok` | `ok` | 2/0/0 | 1/0/0 | 0/0/0 | 2/0/0 | `[]` |
| `CR-116` | Unknown component (`COMP-999`) | `validation_error` | `validation_error` | — | — | — | — | `[]` |
| `CR-117` | Unsupported `change_type` (`obsolete_part`) | `validation_error` | `validation_error` | — | — | — | — | `[]` |
| `CR-118` | Obsolete component (`COMP-166`) | `ok` | `ok` | 2/0/0 | 1/0/0 | 3/0/0 | 4/0/0 | `[]` |

*(Unexpected IDs: `[]` across all 18 requests.)*

---

## 3. Failure Analysis — Real Engine Limitations Discovered

1. **Unhandled `KeyError` on dangling `parent_assembly_id` (`CR-112`):**
   - `src/engine/bom_traversal.py` (`find_parent_assemblies`) checks `assembly = data["assembly_lookup"].get(assembly_id)` for the child, then reads `parent_id = assembly["parent_assembly_id"]` and adds `parent_id` (`A-999`) into `all_affected` **without checking whether `parent_id` exists in `data["assembly_lookup"]`**.
   - `src/engine/lineage.py` (`find_affected_products`) then executes `assembly = data["assembly_lookup"][assembly_id]`, crashing with `KeyError: 'A-999'`.

2. **Unhandled `KeyError` on dangling `product_id` (`CR-113`):**
   - `src/engine/lineage.py` (`find_affected_products`) executes `product = data["product_lookup"][product_id]` without checking whether `product_id` exists in `product_lookup`, crashing with `KeyError: 'P-999'`.

3. **Unhandled `KeyError` on dangling BOM `assembly_id` (`CR-114`):**
   - `src/engine/bom_traversal.py` (`find_directly_affected_assemblies`) adds `line["assembly_id"]` (`A-998`) from `bom_lines.csv` **without checking whether `assembly_id` exists in `data["assembly_lookup"]`**, causing `lineage.py` to crash with `KeyError: 'A-998'`.

4. **Strengths confirmed by `benchmark_v2`:**
   - Unused components (`CR-101`, `CR-102`), duplicate BOM ref_designators (`CR-103`), 4-level hierarchies (`CR-103`, `CR-107`), multi-child parent evidence (`CR-104`), mixed direct+parent assemblies (`CR-105`), cyclic parent-child graphs (`CR-115`), orphaned tests/documents (`CR-111`), and `new_supplier_same_spec` filtering (`CR-108`–`CR-110`) all produced 100% accurate IDs, `impact_type` labels, and evidence sets.
