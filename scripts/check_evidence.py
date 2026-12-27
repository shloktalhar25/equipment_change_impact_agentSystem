import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

results_path = BASE_DIR / "data" / "generated" / "impact_results.json"

with open(results_path, "r", encoding="utf-8") as file:
    results = json.load(file)

categories = [
    "affected_assemblies",
    "affected_products",
    "affected_tests",
    "affected_documents"
]

for report in results:
    print(f"\nRequest: {report['request_id']}")

    impact = report["impact"]

    for category in categories:
        records = impact[category]
        records_with_evidence = [
            record for record in records
            if record.get("evidence")
        ]

        print(
            f"{category}: "
            f"{len(records_with_evidence)}/{len(records)} "
            "records have evidence"
        )