import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_impact_engine import (
    CATEGORIES,
    calculate_metrics,
    evaluate_evidence_ids,
    evaluate_impact_types,
    extract_ids,
)
from src.engine.impact_engine import analyze_change

DATA_DIR = ROOT / "data" / "benchmark_v2"


def load_csv(name):
    with open(DATA_DIR / name, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_benchmark_data():
    products = load_csv("products.csv")
    assemblies = load_csv("assemblies.csv")
    components = load_csv("components.csv")
    bom_lines = load_csv("bom_lines.csv")
    tests = load_csv("tests.csv")
    documents = load_csv("documents.csv")

    bom_by_component = defaultdict(list)
    bom_by_assembly = defaultdict(list)
    for line in bom_lines:
        bom_by_component[line["component_id"]].append(line)
        bom_by_assembly[line["assembly_id"]].append(line)

    tests_by_assembly = defaultdict(list)
    tests_by_class = defaultdict(list)
    for t in tests:
        if t["applies_to_assembly_id"]:
            tests_by_assembly[t["applies_to_assembly_id"]].append(t)
        if t["applies_to_component_class"]:
            tests_by_class[t["applies_to_component_class"]].append(t)

    docs_by_assembly = defaultdict(list)
    docs_by_class = defaultdict(list)
    for d in documents:
        if d["linked_assembly_id"]:
            docs_by_assembly[d["linked_assembly_id"]].append(d)
        if d["linked_component_class"]:
            docs_by_class[d["linked_component_class"]].append(d)

    return {
        "products": products,
        "assemblies": assemblies,
        "components": components,
        "bom_lines": bom_lines,
        "tests": tests,
        "documents": documents,
        "product_lookup": {r["product_id"]: r for r in products},
        "assembly_lookup": {r["assembly_id"]: r for r in assemblies},
        "component_lookup": {r["component_id"]: r for r in components},
        "bom_by_component": dict(bom_by_component),
        "bom_by_assembly": dict(bom_by_assembly),
        "tests_by_assembly": dict(tests_by_assembly),
        "tests_by_class": dict(tests_by_class),
        "documents_by_assembly": dict(docs_by_assembly),
        "documents_by_class": dict(docs_by_class),
    }


def main():
    data = load_benchmark_data()
    crs = load_csv("change_requests.csv")
    expected_list = json.loads((DATA_DIR / "expected_results.json").read_text(encoding="utf-8"))
    expected_by_id = {x["request_id"]: x for x in expected_list}

    results = []
    for cr in crs:
        rid = cr["request_id"]
        exp = expected_by_id[rid]
        actual_status = "ok"
        error_msg = None
        impact = None

        try:
            impact = analyze_change(cr["component_id"], cr["change_type"], data)
        except ValueError as err:
            actual_status = "validation_error"
            error_msg = f"ValueError: {err}"
        except Exception as err:
            actual_status = "runtime_crash"
            error_msg = f"{type(err).__name__}: {err}"

        entry = {
            "request_id": rid,
            "change_type": cr["change_type"],
            "component_id": cr["component_id"],
            "expected_status": exp["expected_status"],
            "actual_status": actual_status,
            "status_match": exp["expected_status"] == actual_status,
            "error": error_msg,
            "rule_note": exp["rule_note"],
            "categories": {},
        }

        if exp["expected_status"] == "ok":
            for cat, (key, id_field) in CATEGORIES.items():
                exp_ids = set(exp[key].keys())
                pred_records = impact[key] if impact is not None else []
                pred_ids = extract_ids(pred_records, id_field)
                m = calculate_metrics(exp_ids, pred_ids)
                if cat == "assemblies":
                    m["impact_type_audit"] = evaluate_impact_types(exp[key], pred_records)
                m["evidence_audit"] = evaluate_evidence_ids(cat, id_field, exp[key], pred_records)
                entry["categories"][cat] = m

        results.append(entry)

    out_path = DATA_DIR / "evaluation_results_v2.json"
    out_path.write_text(json.dumps(results, indent=4), encoding="utf-8")

    ok_entries = [r for r in results if r["expected_status"] == "ok"]
    print(f"Evaluated {len(results)} requests ({len(ok_entries)} impact-producing/zero-impact, {len(results)-len(ok_entries)} validation-error).")
    print(f"Status matches: {sum(r['status_match'] for r in results)}/{len(results)}")

    print("\n===== BENCHMARK V2 CATEGORY SUMMARY (expected_status == 'ok') =====")
    for cat in CATEGORIES:
        tp = sum(r["categories"][cat]["TP"] for r in ok_entries)
        fp = sum(r["categories"][cat]["FP"] for r in ok_entries)
        fn = sum(r["categories"][cat]["FN"] for r in ok_entries)
        p = tp / (tp + fp) if (tp + fp) else 1.0
        r = tp / (tp + fn) if (tp + fn) else 1.0
        f1 = 2 * p * r / (p + r) if (p + r) else 0.0
        exact = sum(r["categories"][cat]["exact_match"] for r in ok_entries)
        ev_ok = sum(r["categories"][cat]["evidence_audit"]["exact_matches"] for r in ok_entries)
        ev_chk = sum(r["categories"][cat]["evidence_audit"]["checked"] for r in ok_entries)
        print(f"{cat.upper():10s} | TP={tp:3d} FP={fp:2d} FN={fn:2d} | P={p:.2%} R={r:.2%} F1={f1:.2%} | Exact={exact}/{len(ok_entries)} | Evidence={ev_ok}/{ev_chk}")

    print("\n===== FAILURES / CRASHES / MISMATCHES =====")
    for r in results:
        bad_cats = [c for c, m in r["categories"].items() if not m["exact_match"]]
        if not r["status_match"] or bad_cats:
            print(f"{r['request_id']} ({r['change_type']}, {r['component_id']}): expected={r['expected_status']}, actual={r['actual_status']}, err={r['error']}, mismatched_cats={bad_cats}")


if __name__ == "__main__":
    main()
