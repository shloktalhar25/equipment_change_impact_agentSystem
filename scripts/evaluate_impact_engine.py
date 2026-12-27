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

            request_result["categories"][category] = metrics

        evaluation_results.append(request_result)

    output_path = (
        PROJECT_ROOT
        / "data"
        / "generated"
        / "evaluation_results.json"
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
