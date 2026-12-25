
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

answer_file = BASE_DIR / "answer_key" / "answer_key.json"

with open(answer_file, encoding="utf-8") as file:
    answers = json.load(file)

# Find CR-001
cr001 = next(
    item for item in answers
    if item["request_id"] == "CR-001"
)

print("\n========== CR-001 DETAILED VALIDATION ==========")

print("\nChanged component:")
print(cr001["changed_component"])

print("\nAffected assemblies:")

for assembly_id, details in cr001["affected_assemblies"].items():
    print(
        assembly_id,
        "|",
        details["impact_type"],
        "|",
        details["source_record_ids"]
    )

print("\nAffected products:")

for product_id in cr001["affected_products"]:
    print(product_id)

print("\nAffected tests:", len(cr001["affected_tests"]))
print("Affected documents:", len(cr001["affected_documents"]))

# Verify six direct boards
direct_boards = [
    item for item in cr001["affected_assemblies"].values()
    if item["impact_type"] == "direct"
]

assert len(direct_boards) == 6
assert len(cr001["affected_assemblies"]) == 12
assert len(cr001["affected_products"]) == 3

print("\nAll CR-001 assertions passed!")
