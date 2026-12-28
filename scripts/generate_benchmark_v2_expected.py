import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "benchmark_v2"

RULE_NOTES = {
    "CR-101": "Unused component (relay, 0 BOM lines, 0 class-linked tests/docs): zero impacts across all 4 categories.",
    "CR-102": "Unused component (capacitor, 0 BOM lines): 0 assemblies/products, but capacitor class-linked tests/docs still apply.",
    "CR-103": "Duplicate BOM refs (R10, R11 on A-024): A-024 deduplicated to 1 direct assembly with 2 BOM evidence entries; 4-level upward traversal.",
    "CR-104": "Multi-child parent aggregation (A-024 and A-025 under A-023): A-023 must record both child-to-parent relationships in evidence.",
    "CR-105": "Mixed direct+parent (COMP-155 on A-022 and child A-023): A-022 remains direct and includes both BOM and child-to-parent evidence.",
    "CR-106": "Shared component across 3 products (P-001, P-004, P-005): all direct, parent, and product impacts captured.",
    "CR-107": "remove_part on 4-level leaf (A-025): full upward traversal through A-023, A-022, A-021, and P-004.",
    "CR-108": "new_supplier_same_spec (sensor): restricted to incoming_inspection tests and supplier_qualification docs (assembly + class).",
    "CR-109": "new_supplier_same_spec (inductor): 0 incoming_inspection tests and 0 supplier_qualification docs exist; only assemblies/products affected.",
    "CR-110": "new_supplier_same_spec (connector): class-linked supplier_qualification doc DOC-045 included; non-qualification docs excluded.",
    "CR-111": "Orphaned test/doc (TEST-046, DOC-047 pointing to A-999): orphaned records ignored; valid A-028/A-026/P-005 impacts returned.",
    "CR-112": "Dangling parent_assembly_id (A-029 -> A-999): valid A-029 and P-005 should be returned without crashing on missing A-999.",
    "CR-113": "Dangling product_id (A-030 -> P-999): valid A-030 should be returned with 0 products without crashing on missing P-999.",
    "CR-114": "Dangling BOM assembly_id (BOM-0175 -> A-998): missing assembly A-998 should not crash; 0 valid assemblies/products.",
    "CR-115": "Cyclic parent_assembly_id (A-031 <-> A-032): traversal must terminate; A-031 is direct, A-032 is parent, P-005 affected.",
    "CR-116": "Unknown component_id (COMP-999): engine should reject with ValueError.",
    "CR-117": "Unsupported change_type (obsolete_part): engine should reject with ValueError.",
    "CR-118": "Obsolete component (COMP-166, replace_part): processed normally across A-026, A-028, and P-005.",
}


def read_csv(name):
    with open(DATA_DIR / name, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main():
    products = {r["product_id"]: r for r in read_csv("products.csv")}
    assemblies = {r["assembly_id"]: r for r in read_csv("assemblies.csv")}
    components = {r["component_id"]: r for r in read_csv("components.csv")}
    bom_lines = read_csv("bom_lines.csv")
    tests = read_csv("tests.csv")
    documents = read_csv("documents.csv")
    crs = read_csv("change_requests.csv")

    expected_list = []
    valid_types = {"replace_part", "remove_part", "new_supplier_same_spec"}

    for cr in crs:
        rid = cr["request_id"]
        ctype = cr["change_type"]
        cid = cr["component_id"]

        if ctype not in valid_types or cid not in components:
            expected_list.append({
                "request_id": rid,
                "change_type": ctype,
                "component_id": cid,
                "expected_status": "validation_error",
                "rule_note": RULE_NOTES[rid],
                "affected_assemblies": {},
                "affected_products": {},
                "affected_tests": {},
                "affected_documents": {},
            })
            continue

        comp_class = components[cid]["class"]
        affected_assemblies = {}

        # Direct BOM impacts (only valid assemblies)
        for line in bom_lines:
            if line["component_id"] != cid:
                continue
            aid = line["assembly_id"]
            if aid not in assemblies:
                continue
            if aid not in affected_assemblies:
                affected_assemblies[aid] = {
                    "assembly_id": aid,
                    "impact_type": "direct",
                    "source_record_ids": [],
                }
            src = f"BOM:{aid}:{cid}:{line['ref_designator']}"
            if src not in affected_assemblies[aid]["source_record_ids"]:
                affected_assemblies[aid]["source_record_ids"].append(src)

        # Upward parent traversal (skip missing parents, guard cycles)
        visited = set(affected_assemblies.keys())
        frontier = list(affected_assemblies.keys())
        while frontier:
            nxt = []
            for aid in frontier:
                pid = assemblies[aid]["parent_assembly_id"]
                if not pid or pid not in assemblies:
                    continue
                if pid not in affected_assemblies:
                    affected_assemblies[pid] = {
                        "assembly_id": pid,
                        "impact_type": "parent",
                        "source_record_ids": [],
                    }
                for src in (f"ASSEMBLY:{aid}", f"ASSEMBLY:{pid}"):
                    if src not in affected_assemblies[pid]["source_record_ids"]:
                        affected_assemblies[pid]["source_record_ids"].append(src)
                affected_assemblies[pid]["source_record_ids"].sort()
                if pid not in visited:
                    visited.add(pid)
                    nxt.append(pid)
            frontier = nxt

        # Products (skip missing products)
        affected_products = {}
        for aid in sorted(affected_assemblies.keys()):
            pid = assemblies[aid]["product_id"]
            if pid not in products:
                continue
            if pid not in affected_products:
                affected_products[pid] = {"product_id": pid, "source_record_ids": []}
            src = f"ASSEMBLY:{aid}"
            if src not in affected_products[pid]["source_record_ids"]:
                affected_products[pid]["source_record_ids"].append(src)

        # Tests
        affected_tests = {}
        for t in tests:
            if ctype == "new_supplier_same_spec" and t["type"] != "incoming_inspection":
                continue
            if (t["applies_to_assembly_id"] in affected_assemblies) or (t["applies_to_component_class"] == comp_class):
                affected_tests[t["test_id"]] = {
                    "test_id": t["test_id"],
                    "source_record_ids": [t["test_id"]],
                }

        # Documents
        affected_documents = {}
        for d in documents:
            if ctype == "new_supplier_same_spec" and d["type"] != "supplier_qualification":
                continue
            if (d["linked_assembly_id"] in affected_assemblies) or (d["linked_component_class"] == comp_class):
                affected_documents[d["doc_id"]] = {
                    "doc_id": d["doc_id"],
                    "source_record_ids": [d["doc_id"]],
                }

        expected_list.append({
            "request_id": rid,
            "change_type": ctype,
            "component_id": cid,
            "expected_status": "ok",
            "rule_note": RULE_NOTES[rid],
            "affected_assemblies": affected_assemblies,
            "affected_products": affected_products,
            "affected_tests": affected_tests,
            "affected_documents": affected_documents,
        })

    out_path = DATA_DIR / "expected_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(expected_list, f, indent=4)
    print(f"Saved independent expected results to {out_path} ({len(expected_list)} requests).")


if __name__ == "__main__":
    main()
