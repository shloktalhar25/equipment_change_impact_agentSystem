import csv
import json
import sys
from pathlib import Path

# Ensure project root is available for imports
BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.engine.data_loader import load_engine_data
from src.engine.impact_engine import analyze_change


DATA_DIR = BASE_DIR / "data" / "generated"


def load_change_requests():

    filepath = DATA_DIR / "change_requests.csv"

    with open(filepath, "r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def run_all_requests():

    data = load_engine_data()
    requests = load_change_requests()

    results = []

    for request in requests:

        print(f"Processing {request['request_id']}...")

        impact = analyze_change(
            component_id=request["component_id"],
            change_type=request["change_type"],
            data=data
        )

        result = {
            "request_id": request["request_id"],
            "change_type": request["change_type"],
            "description": request["description"],
            "changed_component": impact["changed_component"],
            "replacement_component_id": (
                request["replacement_component_id"] or None
            ),
            "replacement_part_number": (
                request["replacement_part_number"] or None
            ),
            "new_supplier": request["new_supplier"] or None,
            "impact": impact
        }

        results.append(result)

    output_path = DATA_DIR / "impact_results.json"

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("\nImpact analysis completed.")
    print(f"Requests processed: {len(results)}")
    print(f"Output saved to: {output_path}")

    return results


if __name__ == "__main__":
    run_all_requests()