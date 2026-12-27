
import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.agent.explanation_agent import generate_engineering_suggestions

INPUT_PATH = PROJECT_ROOT / "data/generated/impact_results.json"

OUTPUT_DIR = PROJECT_ROOT / "data/generated/suggestion_evaluation"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

with open(INPUT_PATH, "r", encoding="utf-8") as file:
    reports = json.load(file)

results = []
successful = 0
failed = 0

for index, report in enumerate(reports):

    request_id = report["request_id"]

    print(f"\nProcessing {request_id} ({index + 1}/{len(reports)})")

    try:
        result = generate_engineering_suggestions(report)

        output_path = OUTPUT_DIR / f"{request_id}.json"

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(result, file, indent=2, ensure_ascii=False)

        successful += 1

        results.append({
            "request_id": request_id,
            "status": "success",
            "total_suggestions": result["total_suggestions"]
        })

        print(f"SUCCESS: {result['total_suggestions']} suggestions")

    except Exception as error:

        failed += 1

        results.append({
            "request_id": request_id,
            "status": "failed",
            "error": str(error)
        })

        print(f"FAILED: {error}")

    if index < len(reports) - 1:
        print("Waiting 60 seconds...")
        time.sleep(60)

summary = {
    "total_change_requests": len(reports),
    "successful": successful,
    "failed": failed,
    "results": results
}

summary_path = OUTPUT_DIR / "batch_summary.json"

with open(summary_path, "w", encoding="utf-8") as file:
    json.dump(summary, file, indent=2)

print("\n========== BATCH RESULTS ==========")
print(f"Total: {len(reports)}")
print(f"Successful: {successful}")
print(f"Failed: {failed}")
print(f"Success rate: {successful / len(reports) * 100:.1f}%")
print(f"Summary saved to: {summary_path}")
