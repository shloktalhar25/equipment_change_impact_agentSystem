
import csv
import random
from pathlib import Path
from collections import Counter

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

SEED = 42
rng = random.Random(SEED)

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "generated"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def save_csv(filename, records):
    if not records:
        raise ValueError(f"No records to save: {filename}")

    filepath = OUTPUT_DIR / filename

    with open(filepath, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)

    print(f"Generated {filename}: {len(records)} records")


# --------------------------------------------------
# 1. PRODUCTS
# --------------------------------------------------

products = [
    {"product_id": "P-001", "name": "Spectrometer"},
    {"product_id": "P-002", "name": "Chromatography Analyzer"},
    {"product_id": "P-003", "name": "Particle Size Analyzer"},
]


# --------------------------------------------------
# 2. ASSEMBLIES
# Three levels: Product Assembly -> Module -> Board
# --------------------------------------------------

assemblies = []
board_ids = []
product_board_mapping = {}

assembly_counter = 1

board_distribution = {
    "P-001": [2, 1],
    "P-002": [2, 2],
    "P-003": [2, 2],
}

for product in products:
    product_id = product["product_id"]

    root_id = f"A-{assembly_counter:03d}"
    assembly_counter += 1

    assemblies.append({
        "assembly_id": root_id,
        "product_id": product_id,
        "parent_assembly_id": "",
        "name": f"{product['name']} Main Assembly",
        "revision": "Rev-A"
    })

    product_board_mapping[product_id] = []

    for module_index, board_count in enumerate(
        board_distribution[product_id], start=1
    ):
        module_id = f"A-{assembly_counter:03d}"
        assembly_counter += 1

        assemblies.append({
            "assembly_id": module_id,
            "product_id": product_id,
            "parent_assembly_id": root_id,
            "name": f"{product['name']} Module {module_index}",
            "revision": "Rev-A"
        })

        for board_index in range(1, board_count + 1):
            board_id = f"A-{assembly_counter:03d}"
            assembly_counter += 1

            assemblies.append({
                "assembly_id": board_id,
                "product_id": product_id,
                "parent_assembly_id": module_id,
                "name": f"{product['name']} PCB {module_index}-{board_index}",
                "revision": "Rev-A"
            })

            board_ids.append(board_id)
            product_board_mapping[product_id].append(board_id)


# --------------------------------------------------
# 3. COMPONENTS
# --------------------------------------------------

component_classes = [
    "capacitor",
    "resistor",
    "chip",
    "connector",
    "diode",
    "inductor",
    "transistor"
]

suppliers = [
    "Supplier-A",
    "Supplier-B",
    "Supplier-C",
    "Supplier-D"
]

lifecycle_statuses = [
    "active",
    "active",
    "active",
    "discontinued"
]

components = []

# Reserve the first component for the shared capacitor case.
components.append({
    "component_id": "COMP-001",
    "part_number": "C-1001",
    "class": "capacitor",
    "supplier": "Supplier-A",
    "lifecycle_status": "active"
})

for i in range(2, 151):
    component_class = rng.choice(component_classes)

    prefixes = {
        "capacitor": "C",
        "resistor": "R",
        "chip": "IC",
        "connector": "CN",
        "diode": "D",
        "inductor": "L",
        "transistor": "Q"
    }

    components.append({
        "component_id": f"COMP-{i:03d}",
        "part_number": f"{prefixes[component_class]}-{i:04d}",
        "class": component_class,
        "supplier": rng.choice(suppliers),
        "lifecycle_status": rng.choice(lifecycle_statuses)
    })


# --------------------------------------------------
# 4. BOM LINES
# --------------------------------------------------

bom_lines = []

shared_component_id = "COMP-001"

# Exactly two boards per product will use C-1001.
shared_boards = []

for product_id in ["P-001", "P-002", "P-003"]:
    shared_boards.extend(product_board_mapping[product_id][:2])

component_pool = [
    component["component_id"]
    for component in components
    if component["component_id"] != shared_component_id
]

for board_id in board_ids:

    selected_components = rng.sample(
        component_pool,
        rng.randint(12, 16)
    )

    # Add shared capacitor to exactly six boards.
    if board_id in shared_boards:
        selected_components.append(shared_component_id)

    class_counters = Counter()

    for component_id in selected_components:

        component = next(
            item for item in components
            if item["component_id"] == component_id
        )

        component_class = component["class"]

        prefixes = {
            "capacitor": "C",
            "resistor": "R",
            "chip": "U",
            "connector": "J",
            "diode": "D",
            "inductor": "L",
            "transistor": "Q"
        }

        class_counters[component_class] += 1

        bom_lines.append({
            "bom_line_id": f"BOM-{len(bom_lines) + 1:04d}",
            "assembly_id": board_id,
            "component_id": component_id,
            "ref_designator": (
                f"{prefixes[component_class]}"
                f"{class_counters[component_class]}"
            ),
            "qty": rng.randint(1, 4)
        })


# --------------------------------------------------
# 5. TESTS
# --------------------------------------------------

tests = []

test_types = [
    "functional",
    "electrical",
    "environmental",
    "incoming_inspection",
    "calibration"
]

for i in range(1, 41):

    if i <= 25:
        assembly_id = rng.choice(
            [assembly["assembly_id"] for assembly in assemblies]
        )
        component_class = ""

    else:
        assembly_id = ""
        component_class = rng.choice(component_classes)

    test_type = rng.choice(test_types)

    tests.append({
        "test_id": f"TEST-{i:03d}",
        "name": f"{test_type.replace('_', ' ').title()} Test {i}",
        "type": test_type,
        "applies_to_assembly_id": assembly_id,
        "applies_to_component_class": component_class
    })


# --------------------------------------------------
# 6. DOCUMENTS
# --------------------------------------------------

documents = []

document_types = [
    "drawing",
    "test_procedure",
    "service_manual",
    "supplier_qualification",
    "assembly_instruction"
]

for i in range(1, 41):

    if i <= 25:
        assembly_id = rng.choice(
            [assembly["assembly_id"] for assembly in assemblies]
        )
        component_class = ""

    else:
        assembly_id = ""
        component_class = rng.choice(component_classes)

    document_type = rng.choice(document_types)

    documents.append({
        "doc_id": f"DOC-{i:03d}",
        "title": f"{document_type.replace('_', ' ').title()} {i}",
        "type": document_type,
        "linked_assembly_id": assembly_id,
        "linked_component_class": component_class
    })


# --------------------------------------------------
# 7. VALIDATION
# --------------------------------------------------

shared_usages = [
    line for line in bom_lines
    if line["component_id"] == shared_component_id
]

assert len(products) == 3
assert len(assemblies) == 20
assert len(components) == 150
assert len(tests) == 40
assert len(documents) == 40

assert len(shared_usages) == 6
assert len({
    line["assembly_id"] for line in shared_usages
}) == 6

assert {
    next(
        assembly["product_id"]
        for assembly in assemblies
        if assembly["assembly_id"] == line["assembly_id"]
    )
    for line in shared_usages
} == {"P-001", "P-002", "P-003"}

valid_assembly_ids = {
    assembly["assembly_id"] for assembly in assemblies
}

valid_component_ids = {
    component["component_id"] for component in components
}

for assembly in assemblies:
    parent_id = assembly["parent_assembly_id"]

    if parent_id:
        assert parent_id in valid_assembly_ids

for line in bom_lines:
    assert line["assembly_id"] in valid_assembly_ids
    assert line["component_id"] in valid_component_ids

for test in tests:
    if test["applies_to_assembly_id"]:
        assert test["applies_to_assembly_id"] in valid_assembly_ids

for document in documents:
    if document["linked_assembly_id"]:
        assert document["linked_assembly_id"] in valid_assembly_ids


# --------------------------------------------------
# 8. EXPORT DATASETS
# --------------------------------------------------

datasets = {
    "products.csv": products,
    "assemblies.csv": assemblies,
    "components.csv": components,
    "bom_lines.csv": bom_lines,
    "tests.csv": tests,
    "documents.csv": documents
}

for filename, records in datasets.items():
    save_csv(filename, records)


# --------------------------------------------------
# 9. SUMMARY
# --------------------------------------------------

print("\n========== DATASET SUMMARY ==========")

for filename, records in datasets.items():
    print(f"{filename:<20}: {len(records)}")

print("\nShared capacitor: C-1001")
print(f"Boards using it: {len(shared_usages)}")
print(f"Products covered: {len({'P-001', 'P-002', 'P-003'})}")

print("\nDataset generation completed successfully.")




