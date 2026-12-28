
import csv
import json
from pathlib import Path


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data" / "generated"
OUTPUT_DIR = BASE_DIR / "answer_key"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD CSV DATA
# --------------------------------------------------

def load_csv(filename):
    filepath = DATA_DIR / filename

    with open(filepath, "r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


products = load_csv("products.csv")
assemblies = load_csv("assemblies.csv")
components = load_csv("components.csv")
bom_lines = load_csv("bom_lines.csv")
tests = load_csv("tests.csv")
documents = load_csv("documents.csv")
change_requests = load_csv("change_requests.csv")


# --------------------------------------------------
# LOOKUP DICTIONARIES
# --------------------------------------------------

component_lookup = {
    component["component_id"]: component
    for component in components
}

assembly_lookup = {
    assembly["assembly_id"]: assembly
    for assembly in assemblies
}

product_lookup = {
    product["product_id"]: product
    for product in products
}

# Map each assembly to its parent.
parent_lookup = {
    assembly["assembly_id"]: assembly["parent_assembly_id"]
    for assembly in assemblies
}

# Map each assembly to its BOM lines.
bom_lookup = {}

for line in bom_lines:
    bom_lookup.setdefault(line["assembly_id"], []).append(line)


# --------------------------------------------------
# STEP 1: FIND DIRECTLY AFFECTED ASSEMBLIES
# --------------------------------------------------

def find_direct_assemblies(component_id):

    affected = {}

    for assembly_id, lines in bom_lookup.items():

        matching_lines = [
            line for line in lines
            if line["component_id"] == component_id
        ]

        if matching_lines:
            affected[assembly_id] = matching_lines

    return affected


# --------------------------------------------------
# STEP 2: TRAVERSE PARENT ASSEMBLIES
# --------------------------------------------------

def find_all_affected_assemblies(component_id):

    direct = find_direct_assemblies(component_id)

    affected = {}

    for assembly_id, matching_lines in direct.items():

        affected[assembly_id] = {
            "assembly_id": assembly_id,
            "impact_type": "direct",
            "source_record_ids": [
                (
                    f"BOM:{line['assembly_id']}:"
                    f"{line['component_id']}:"
                    f"{line['ref_designator']}"
                )
                for line in matching_lines
            ]
        }

        current_id = assembly_id

        # Traverse all the way to the root assembly.
        while parent_lookup.get(current_id):

            parent_id = parent_lookup[current_id]

            if parent_id not in affected:
                affected[parent_id] = {
                    "assembly_id": parent_id,
                    "impact_type": "parent",
                    "source_record_ids": []
                }

            for source_id in (f"ASSEMBLY:{current_id}", f"ASSEMBLY:{parent_id}"):
                if source_id not in affected[parent_id]["source_record_ids"]:
                    affected[parent_id]["source_record_ids"].append(source_id)

            affected[parent_id]["source_record_ids"].sort()

            current_id = parent_id

    return affected


# --------------------------------------------------
# STEP 3: FIND AFFECTED PRODUCTS
# --------------------------------------------------

def find_affected_products(affected_assemblies):

    affected_products = {}

    for assembly_id in affected_assemblies:

        assembly = assembly_lookup[assembly_id]
        product_id = assembly["product_id"]

        if product_id not in affected_products:
            affected_products[product_id] = {
                "product_id": product_id,
                "source_record_ids": []
            }

        affected_products[product_id]["source_record_ids"].append(
            f"ASSEMBLY:{assembly_id}"
        )

    return affected_products


# --------------------------------------------------
# STEP 4: FIND AFFECTED TESTS
# --------------------------------------------------

def find_affected_tests(
    affected_assemblies,
    component_class,
    change_type
):

    affected_tests = {}

    for test in tests:

        assembly_match = (
            test["applies_to_assembly_id"] in affected_assemblies
            if test["applies_to_assembly_id"]
            else False
        )

        class_match = (
            test["applies_to_component_class"] == component_class
        )

        if change_type == "new_supplier_same_spec":

            if test["type"] != "incoming_inspection":
                continue

        if assembly_match or class_match:

            affected_tests[test["test_id"]] = {
                "test_id": test["test_id"],
                "name": test["name"],
                "type": test["type"],
                "reason": (
                    "Assembly-linked test"
                    if assembly_match
                    else "Component-class-linked test"
                ),
                "source_record_ids": [test["test_id"]]
            }

    return affected_tests


# --------------------------------------------------
# STEP 5: FIND AFFECTED DOCUMENTS
# --------------------------------------------------

def find_affected_documents(
    affected_assemblies,
    component_class,
    change_type
):

    affected_documents = {}

    for document in documents:

        assembly_match = (
            document["linked_assembly_id"] in affected_assemblies
            if document["linked_assembly_id"]
            else False
        )

        class_match = (
            document["linked_component_class"] == component_class
        )

        if change_type == "new_supplier_same_spec":

            if document["type"] != "supplier_qualification":
                continue

        if assembly_match or class_match:

            affected_documents[document["doc_id"]] = {
                "doc_id": document["doc_id"],
                "title": document["title"],
                "type": document["type"],
                "reason": (
                    "Assembly-linked document"
                    if assembly_match
                    else "Component-class-linked document"
                ),
                "source_record_ids": [document["doc_id"]]
            }

    return affected_documents


# --------------------------------------------------
# STEP 6: PROCESS ONE CHANGE REQUEST
# --------------------------------------------------

def analyze_change_request(request):

    component_id = request["component_id"]
    change_type = request["change_type"]

    component = component_lookup[component_id]
    component_class = component["class"]

    affected_assemblies = find_all_affected_assemblies(
        component_id
    )

    affected_assembly_ids = set(affected_assemblies.keys())

    affected_products = find_affected_products(
        affected_assembly_ids
    )

    affected_tests = find_affected_tests(
        affected_assembly_ids,
        component_class,
        change_type
    )

    affected_documents = find_affected_documents(
        affected_assembly_ids,
        component_class,
        change_type
    )

    return {
        "request_id": request["request_id"],
        "change_type": change_type,

        "changed_component": {
            "component_id": component_id,
            "part_number": component["part_number"],
            "class": component_class
        },

        "replacement_component_id": (
            request["replacement_component_id"]
        ),

        "affected_assemblies": affected_assemblies,

        "affected_products": affected_products,

        "affected_tests": affected_tests,

        "affected_documents": affected_documents
    }


# --------------------------------------------------
# STEP 7: GENERATE ALL 15 ANSWERS
# --------------------------------------------------

answer_key = []

for request in change_requests:

    result = analyze_change_request(request)

    answer_key.append(result)


# --------------------------------------------------
# STEP 8: SAVE ANSWER KEY
# --------------------------------------------------

output_file = OUTPUT_DIR / "answer_key.json"

with open(output_file, "w", encoding="utf-8") as file:

    json.dump(
        answer_key,
        file,
        indent=4
    )


# --------------------------------------------------
# STEP 9: PRINT SUMMARY
# --------------------------------------------------

print("\n========== ANSWER KEY SUMMARY ==========")

for result in answer_key:

    print(f"\nRequest: {result['request_id']}")
    print(f"Change type: {result['change_type']}")

    print(
        "Affected assemblies:",
        len(result["affected_assemblies"])
    )

    print(
        "Affected products:",
        len(result["affected_products"])
    )

    print(
        "Affected tests:",
        len(result["affected_tests"])
    )

    print(
        "Affected documents:",
        len(result["affected_documents"])
    )


print("\nTotal requests processed:", len(answer_key))
print("\nAnswer key saved:", output_file)
