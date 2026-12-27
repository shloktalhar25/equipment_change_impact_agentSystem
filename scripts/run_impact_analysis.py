import csv
import json
import sys
from pathlib import Path
import time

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
    execution_times = []
    for request in requests:

        print(f"Processing {request['request_id']}...")
        start_time = time.perf_counter()
        impact = analyze_change(
            component_id=request["component_id"],
            change_type=request["change_type"],
            data=data
        )
        execution_time = time.perf_counter() - start_time
        execution_times.append({
            "request_id": request["request_id"],
            "execution_time_seconds": execution_time
        })

        print(f"Execution time: {execution_time:.6f} seconds")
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
    average_time = sum(
        item["execution_time_seconds"]
        for item in execution_times
    ) / len(execution_times)

    timing_path = DATA_DIR / "execution_times.json"

    with open(timing_path, "w", encoding="utf-8") as file:
        json.dump({
            "total_requests": len(execution_times),
            "average_time_seconds": average_time,
            "request_timings": execution_times
        }, file, indent=4)

    print(f"\nAverage execution time: {average_time:.6f} seconds")
    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("\nImpact analysis completed.")
    print(f"Requests processed: {len(results)}")
    print(f"Output saved to: {output_path}")

    return results


if __name__ == "__main__":
    run_all_requests()