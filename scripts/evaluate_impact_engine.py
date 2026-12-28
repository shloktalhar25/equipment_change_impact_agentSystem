import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

ANSWER_KEY_PATH = PROJECT_ROOT / "answer_key" / "answer_key.json"
RESULTS_PATH = PROJECT_ROOT / "data" / "generated" / "impact_results.json"

CATEGORIES = {
    "assemblies": ("affected_assemblies", "assembly_id"),
    "products": ("affected_products", "product_id"),
    "tests": ("affected_tests", "test_id"),
    "documents": ("affected_documents", "doc_id"),
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def extract_ids(records, id_field):
    return {
        record[id_field]
        for record in records
    }


def calculate_metrics(expected, predicted):
    true_positive = len(expected & predicted)
    false_positive = len(predicted - expected)
    false_negative = len(expected - predicted)

    precision = (
        true_positive / (true_positive + false_positive)
        if true_positive + false_positive else 1.0
    )

    recall = (
        true_positive / (true_positive + false_negative)
        if true_positive + false_negative else 1.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    return {
        "TP": true_positive,
        "FP": false_positive,
        "FN": false_negative,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "exact_match": expected == predicted,
        "missed_ids": sorted(expected - predicted),
        "unexpected_ids": sorted(predicted - expected),
    }


def normalize_predicted_source_ids(category, record):
    evidence = record.get("evidence", [])
    if category == "assemblies":
        ids = set()
        for ev in evidence:
            if ev.get("source_type") == "bom_line":
                ids.add(f"BOM:{ev['assembly_id']}:{ev['component_id']}:{ev['ref_designator']}")
            elif ev.get("source_type") == "assembly":
                if ev.get("child_assembly_id"):
                    ids.add(f"ASSEMBLY:{ev['child_assembly_id']}")
                if ev.get("parent_assembly_id"):
                    ids.add(f"ASSEMBLY:{ev['parent_assembly_id']}")
        return ids
    if category == "products":
        return {
            f"ASSEMBLY:{ev['source_id']}"
            for ev in evidence
            if ev.get("source_id")
        }
    return {
        ev["source_id"]
        for ev in evidence
        if ev.get("source_id")
    }


def evaluate_impact_types(expected_records, predicted_records):
    pred_by_id = {r["assembly_id"]: r for r in predicted_records}
    matched_ids = sorted(set(expected_records.keys()) & set(pred_by_id.keys()))
    matches = 0
    mismatches = []
    for aid in matched_ids:
        exp_type = expected_records[aid].get("impact_type")
        pred_type = pred_by_id[aid].get("impact_type")
        if exp_type == pred_type:
            matches += 1
        else:
            mismatches.append({
                "assembly_id": aid,
                "expected": exp_type,
                "predicted": pred_type,
            })
    return {
        "checked": len(matched_ids),
        "matches": matches,
        "mismatches": mismatches,
    }


def evaluate_evidence_ids(category, id_field, expected_records, predicted_records):
    pred_by_id = {r[id_field]: r for r in predicted_records}
    matched_ids = sorted(set(expected_records.keys()) & set(pred_by_id.keys()))
    exact_matches = 0
    mismatches = []
    for rid in matched_ids:
        exp_sources = set(expected_records[rid].get("source_record_ids", []))
        pred_sources = normalize_predicted_source_ids(category, pred_by_id[rid])
        if exp_sources == pred_sources:
            exact_matches += 1
        else:
            mismatches.append({
                "record_id": rid,
                "expected_source_ids": sorted(exp_sources),
                "predicted_source_ids": sorted(pred_sources),
            })
    return {
        "checked": len(matched_ids),
        "exact_matches": exact_matches,
        "mismatches": mismatches,
    }

def main():
    answer_key = load_json(ANSWER_KEY_PATH)
    predictions = load_json(RESULTS_PATH)

    answer_lookup = {
        item["request_id"]: item
        for item in answer_key
    }

    prediction_lookup = {
        item["request_id"]: item["impact"]
        for item in predictions
    }

    evaluation_results = []

    for request_id, expected_data in answer_lookup.items():
        predicted_data = prediction_lookup.get(request_id)

        if predicted_data is None:
            print(f"Missing prediction: {request_id}")
            continue

        request_result = {
            "request_id": request_id,
            "categories": {}
        }

        for category, (key, id_field) in CATEGORIES.items():
            expected_ids = set(expected_data[key].keys())

            predicted_ids = extract_ids(
                predicted_data[key],
                id_field
            )

            metrics = calculate_metrics(
                expected_ids,
                predicted_ids
            )

            if category == "assemblies":
                metrics["impact_type_audit"] = evaluate_impact_types(
                    expected_data[key],
                    predicted_data[key],
                )

            metrics["evidence_audit"] = evaluate_evidence_ids(
                category,
                id_field,
                expected_data[key],
                predicted_data[key],
            )

            request_result["categories"][category] = metrics

        evaluation_results.append(request_result)

    output_path = (
        PROJECT_ROOT
        / "data"
        / "generated"
        / "evaluation_results_audited.json"
    )

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(evaluation_results, file, indent=4)

    print(f"\nEvaluated requests: {len(evaluation_results)}")
    print(f"Results saved to: {output_path}")
    print_summary(evaluation_results)
    
def print_summary(results):
    print("\n===== DETERMINISTIC ENGINE EVALUATION =====")

    for category in CATEGORIES:
        tp = sum(
            r["categories"][category]["TP"]
            for r in results
        )
        fp = sum(
            r["categories"][category]["FP"]
            for r in results
        )
        fn = sum(
            r["categories"][category]["FN"]
            for r in results
        )

        precision = tp / (tp + fp) if tp + fp else 1.0
        recall = tp / (tp + fn) if tp + fn else 1.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )

        exact_matches = sum(
            r["categories"][category]["exact_match"]
            for r in results
        )

        print(f"\n{category.upper()}")
        print(f"Precision:     {precision:.2%}")
        print(f"Recall:        {recall:.2%}")
        print(f"F1 Score:      {f1:.2%}")
        print(f"Exact Matches: {exact_matches}/{len(results)}")



if __name__ == "__main__":
    main()
