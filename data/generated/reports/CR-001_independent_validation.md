# Independent Validation Report — CR-001

**Target Change Request:** `CR-001`  
**Changed Component:** `COMP-001` (`C-1001`, class: `capacitor`, supplier: `Supplier-A`)  
**Change Type:** `replace_part` (replace `C-1001` with `COMP-018` / `C-0018`)  
**Conclusion:** **MATCH** — All 4 categories (`12` assemblies, `3` products, `19` tests, `18` documents) derived independently from the raw CSVs match `answer_key/answer_key.json` with `0` missing IDs and `0` unexpected IDs.

---

## 1. Methodology

This validation was performed **without** importing or reading `src/engine/impact_engine.py`, `data/generated/impact_results.json`, or `answer_key/generate_answer_key.py`. Only the 7 source CSV files in `data/generated/` were used:

1. **Change & Component Lookup:** Read `CR-001` from `change_requests.csv` (`component_id = COMP-001`, `change_type = replace_part`) and `COMP-001` from `components.csv` (`class = capacitor`).
2. **Direct BOM Impact:** Filter `bom_lines.csv` for `component_id == "COMP-001"` to obtain all matching BOM lines and their `assembly_id` values.
3. **Parent-Child Assembly Traversal:** Read `assemblies.csv` and iteratively follow `parent_assembly_id` upward from every directly affected assembly until reaching root assemblies (`parent_assembly_id == ""`).
4. **Product Lineage:** Map every affected `assembly_id` to its `product_id` in `assemblies.csv`, and look up product names in `products.csv`.
5. **Test Impact:** Filter `tests.csv` where `applies_to_assembly_id` is in the affected assembly set OR `applies_to_component_class == "capacitor"` (no `new_supplier_same_spec` restriction applies because `change_type == "replace_part"`).
6. **Document Impact:** Filter `documents.csv` where `linked_assembly_id` is in the affected assembly set OR `linked_component_class == "capacitor"` (no `new_supplier_same_spec` restriction applies because `change_type == "replace_part"`).
7. **Post-Hoc Comparison:** Compare the independently derived ID sets against `answer_key/answer_key.json` for `CR-001`.

---

## 2. Step-by-Step CSV Derivation

### 2.1 BOM Lines & Directly Affected Assemblies (`6` BOM lines → `6` direct assemblies)

| `bom_line_id` | `assembly_id` | `component_id` | `ref_designator` | `qty` |
| :--- | :--- | :--- | :--- | ---: |
| `BOM-0014` | `A-003` | `COMP-001` | `C3` | 2 |
| `BOM-0028` | `A-004` | `COMP-001` | `C3` | 4 |
| `BOM-0060` | `A-009` | `COMP-001` | `C3` | 4 |
| `BOM-0074` | `A-010` | `COMP-001` | `C3` | 2 |
| `BOM-0115` | `A-016` | `COMP-001` | `C3` | 3 |
| `BOM-0131` | `A-017` | `COMP-001` | `C3` | 2 |

- **Direct assemblies (`6`):** `A-003`, `A-004`, `A-009`, `A-010`, `A-016`, `A-017`

### 2.2 Propagated Parent Assemblies (`6` parent assemblies → `12` total assemblies)

| Parent Assembly | Name | Affected Child Assembly IDs |
| :--- | :--- | :--- |
| `A-002` | Spectrometer Module 1 | `A-003`, `A-004` |
| `A-001` | Spectrometer Main Assembly | `A-002` |
| `A-008` | Chromatography Analyzer Module 1 | `A-009`, `A-010` |
| `A-007` | Chromatography Analyzer Main Assembly | `A-008` |
| `A-015` | Particle Size Analyzer Module 1 | `A-016`, `A-017` |
| `A-014` | Particle Size Analyzer Main Assembly | `A-015` |

- **All affected assemblies (`12`):** `A-001`, `A-002`, `A-003`, `A-004`, `A-007`, `A-008`, `A-009`, `A-010`, `A-014`, `A-015`, `A-016`, `A-017`

### 2.3 Affected Products (`3`)

| `product_id` | Product Name | Supporting Affected Assemblies |
| :--- | :--- | :--- |
| `P-001` | Spectrometer | `A-001`, `A-002`, `A-003`, `A-004` |
| `P-002` | Chromatography Analyzer | `A-007`, `A-008`, `A-009`, `A-010` |
| `P-003` | Particle Size Analyzer | `A-014`, `A-015`, `A-016`, `A-017` |

- **All affected products (`3`):** `P-001`, `P-002`, `P-003`

### 2.4 Applicable Tests (`19`)

| `test_id` | Name | Type | Match Criterion |
| :--- | :--- | :--- | :--- |
| `TEST-002` | Functional Test 2 | `functional` | `applies_to_assembly_id = A-010` |
| `TEST-003` | Environmental Test 3 | `environmental` | `applies_to_assembly_id = A-008` |
| `TEST-004` | Incoming Inspection Test 4 | `incoming_inspection` | `applies_to_assembly_id = A-010` |
| `TEST-005` | Electrical Test 5 | `electrical` | `applies_to_assembly_id = A-003` |
| `TEST-006` | Calibration Test 6 | `calibration` | `applies_to_assembly_id = A-009` |
| `TEST-007` | Incoming Inspection Test 7 | `incoming_inspection` | `applies_to_assembly_id = A-007` |
| `TEST-008` | Calibration Test 8 | `calibration` | `applies_to_assembly_id = A-004` |
| `TEST-009` | Electrical Test 9 | `electrical` | `applies_to_assembly_id = A-008` |
| `TEST-010` | Electrical Test 10 | `electrical` | `applies_to_assembly_id = A-009` |
| `TEST-011` | Functional Test 11 | `functional` | `applies_to_assembly_id = A-003` |
| `TEST-014` | Incoming Inspection Test 14 | `incoming_inspection` | `applies_to_assembly_id = A-010` |
| `TEST-015` | Incoming Inspection Test 15 | `incoming_inspection` | `applies_to_assembly_id = A-004` |
| `TEST-016` | Incoming Inspection Test 16 | `incoming_inspection` | `applies_to_assembly_id = A-010` |
| `TEST-017` | Calibration Test 17 | `calibration` | `applies_to_assembly_id = A-009` |
| `TEST-019` | Functional Test 19 | `functional` | `applies_to_assembly_id = A-015` |
| `TEST-021` | Environmental Test 21 | `environmental` | `applies_to_assembly_id = A-014` |
| `TEST-023` | Functional Test 23 | `functional` | `applies_to_assembly_id = A-001` |
| `TEST-024` | Calibration Test 24 | `calibration` | `applies_to_assembly_id = A-008` |
| `TEST-034` | Incoming Inspection Test 34 | `incoming_inspection` | `applies_to_component_class = capacitor` |

### 2.5 Applicable Documents (`18`)

| `doc_id` | Title | Type | Match Criterion |
| :--- | :--- | :--- | :--- |
| `DOC-001` | Supplier Qualification 1 | `supplier_qualification` | `linked_assembly_id = A-010` |
| `DOC-003` | Drawing 3 | `drawing` | `linked_assembly_id = A-015` |
| `DOC-007` | Assembly Instruction 7 | `assembly_instruction` | `linked_assembly_id = A-001` |
| `DOC-008` | Supplier Qualification 8 | `supplier_qualification` | `linked_assembly_id = A-015` |
| `DOC-009` | Test Procedure 9 | `test_procedure` | `linked_assembly_id = A-002` |
| `DOC-010` | Service Manual 10 | `service_manual` | `linked_assembly_id = A-017` |
| `DOC-012` | Drawing 12 | `drawing` | `linked_assembly_id = A-015` |
| `DOC-013` | Service Manual 13 | `service_manual` | `linked_assembly_id = A-007` |
| `DOC-015` | Supplier Qualification 15 | `supplier_qualification` | `linked_assembly_id = A-010` |
| `DOC-016` | Drawing 16 | `drawing` | `linked_assembly_id = A-016` |
| `DOC-017` | Assembly Instruction 17 | `assembly_instruction` | `linked_assembly_id = A-001` |
| `DOC-018` | Test Procedure 18 | `test_procedure` | `linked_assembly_id = A-008` |
| `DOC-019` | Assembly Instruction 19 | `assembly_instruction` | `linked_assembly_id = A-010` |
| `DOC-020` | Assembly Instruction 20 | `assembly_instruction` | `linked_assembly_id = A-001` |
| `DOC-021` | Drawing 21 | `drawing` | `linked_assembly_id = A-014` |
| `DOC-022` | Drawing 22 | `drawing` | `linked_assembly_id = A-008` |
| `DOC-023` | Drawing 23 | `drawing` | `linked_assembly_id = A-015` |
| `DOC-025` | Assembly Instruction 25 | `assembly_instruction` | `linked_assembly_id = A-010` |

---

## 3. Comparison vs. `answer_key/answer_key.json`

| Category | Answer Key Count | Independently Derived Count | Missing IDs | Unexpected IDs | Result |
| :--- | ---: | ---: | :--- | :--- | :--- |
| `assemblies` | 12 | 12 | `[]` | `[]` | **Match** |
| `products` | 3 | 3 | `[]` | `[]` | **Match** |
| `tests` | 19 | 19 | `[]` | `[]` | **Match** |
| `documents` | 18 | 18 | `[]` | `[]` | **Match** |

**Final Conclusion:** **MATCH** — `answer_key/answer_key.json` for `CR-001` is fully supported by the source CSV datasets under the documented business rules.
