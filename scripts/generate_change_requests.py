import csv
import random
from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

SEED = 42
rng = random.Random(SEED)

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "generated"

COMPONENTS_FILE = DATA_DIR / "components.csv"
BOM_FILE = DATA_DIR / "bom_lines.csv"

OUTPUT_FILE = DATA_DIR / "change_requests.csv"


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

def load_csv(filepath):
    with open(filepath, "r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


components = load_csv(COMPONENTS_FILE)
bom_lines = load_csv(BOM_FILE)

component_lookup = {
    component["component_id"]: component
    for component in components
}

# Only components actually used in an assembly.
used_component_ids = sorted({
    line["component_id"]
    for line in bom_lines
})

used_components = [
    component_lookup[cid]
    for cid in used_component_ids
]


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_unused_replacement(source_component_id, excluded_ids):
    source = component_lookup[source_component_id]

    # Prefer a replacement not already used in the BOM.
    candidates = [
        component
        for component in components
        if component["class"] == source["class"]
        and component["component_id"] != source_component_id
        and component["component_id"] not in excluded_ids
        and component["component_id"] not in used_component_ids
    ]

    # Fallback: any existing component of the same class.
    if not candidates:
        candidates = [
            component
            for component in components
            if component["class"] == source["class"]
            and component["component_id"] != source_component_id
            and component["component_id"] not in excluded_ids
        ]

    if not candidates:
        raise ValueError(
            f"No replacement available for {source_component_id}"
        )

    return rng.choice(candidates)


def generate_new_supplier(old_supplier):
    suppliers = [
        "Supplier-A",
        "Supplier-B",
        "Supplier-C",
        "Supplier-D",
        "Supplier-E",
        "Supplier-F"
    ]

    alternatives = [
        supplier
        for supplier in suppliers
        if supplier != old_supplier
    ]

    return rng.choice(alternatives)


# --------------------------------------------------
# SELECT 15 DISTINCT SOURCE COMPONENTS
# --------------------------------------------------

# Include COMP-001 to test the six-board edge case.
shared_component = component_lookup["COMP-001"]

remaining_components = [
    component
    for component in used_components
    if component["component_id"] != "COMP-001"
]

rng.shuffle(remaining_components)

if len(remaining_components) < 14:
    raise ValueError("Not enough used components for 15 requests.")

selected_sources = [
    shared_component,
    *remaining_components[:14]
]

replace_sources = selected_sources[:5]
remove_sources = selected_sources[5:10]
supplier_sources = selected_sources[10:15]

source_ids = {
    component["component_id"]
    for component in selected_sources
}


# --------------------------------------------------
# GENERATE CHANGE REQUESTS
# --------------------------------------------------

change_requests = []
used_replacements = set()

# 1. REPLACE PART — 5 requests

for index, component in enumerate(replace_sources, start=1):

    old_id = component["component_id"]

    replacement = get_unused_replacement(
        old_id,
        source_ids | used_replacements
    )

    used_replacements.add(replacement["component_id"])

    change_requests.append({
        "request_id": f"CR-{index:03d}",
        "change_type": "replace_part",
        "component_id": old_id,
        "part_number": component["part_number"],
        "replacement_component_id": replacement["component_id"],
        "replacement_part_number": replacement["part_number"],
        "new_supplier": "",
        "description": (
            f"Replace {component['part_number']} with "
            f"{replacement['part_number']} on every board."
        )
    })


# 2. REMOVE PART — 5 requests

for index, component in enumerate(remove_sources, start=6):

    change_requests.append({
        "request_id": f"CR-{index:03d}",
        "change_type": "remove_part",
        "component_id": component["component_id"],
        "part_number": component["part_number"],
        "replacement_component_id": "",
        "replacement_part_number": "",
        "new_supplier": "",
        "description": (
            f"Remove {component['part_number']} "
            f"from every assembly where it is used."
        )
    })


# 3. NEW SUPPLIER, SAME SPEC — 5 requests

for index, component in enumerate(supplier_sources, start=11):

    new_supplier = generate_new_supplier(component["supplier"])

    change_requests.append({
        "request_id": f"CR-{index:03d}",
        "change_type": "new_supplier_same_spec",
        "component_id": component["component_id"],
        "part_number": component["part_number"],
        "replacement_component_id": "",
        "replacement_part_number": "",
        "new_supplier": new_supplier,
        "description": (
            f"Change supplier of {component['part_number']} "
            f"from {component['supplier']} to {new_supplier}. "
            f"Specification remains unchanged."
        )
    })


# --------------------------------------------------
# VALIDATION
# --------------------------------------------------

assert len(change_requests) == 15

assert sum(
    r["change_type"] == "replace_part"
    for r in change_requests
) == 5

assert sum(
    r["change_type"] == "remove_part"
    for r in change_requests
) == 5

assert sum(
    r["change_type"] == "new_supplier_same_spec"
    for r in change_requests
) == 5

assert len({
    r["component_id"] for r in change_requests
}) == 15

for request in change_requests:
    assert request["component_id"] in component_lookup

    if request["change_type"] == "replace_part":
        assert request["replacement_component_id"] in component_lookup

        old_class = component_lookup[
            request["component_id"]
        ]["class"]

        new_class = component_lookup[
            request["replacement_component_id"]
        ]["class"]

        assert old_class == new_class


# --------------------------------------------------
# EXPORT
# --------------------------------------------------

with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:

    writer = csv.DictWriter(
        file,
        fieldnames=list(change_requests[0].keys())
    )

    writer.writeheader()
    writer.writerows(change_requests)


# --------------------------------------------------
# SUMMARY
# --------------------------------------------------

print("\n========== CHANGE REQUEST SUMMARY ==========")

for request in change_requests:
    print(
        f"{request['request_id']} | "
        f"{request['change_type']} | "
        f"{request['part_number']}"
    )

print("\nTotal requests:", len(change_requests))
print("Replacement requests: 5")
print("Removal requests: 5")
print("Supplier requests: 5")
print("\nSaved:", OUTPUT_FILE)
