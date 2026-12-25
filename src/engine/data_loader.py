
import csv
from pathlib import Path
from collections import defaultdict


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "generated"


def load_csv(filename):
    filepath = DATA_DIR / filename

    if not filepath.exists():
        raise FileNotFoundError(
            f"Dataset not found: {filepath}"
        )

    with open(filepath, "r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def build_index(records, key):
    index = {}

    for record in records:
        record_key = record[key]

        if record_key in index:
            raise ValueError(
                f"Duplicate {key}: {record_key}"
            )

        index[record_key] = record

    return index


def load_engine_data():

    # Load all datasets
    products = load_csv("products.csv")
    assemblies = load_csv("assemblies.csv")
    components = load_csv("components.csv")
    bom_lines = load_csv("bom_lines.csv")
    tests = load_csv("tests.csv")
    documents = load_csv("documents.csv")

    # Primary lookup dictionaries
    product_lookup = build_index(products, "product_id")
    assembly_lookup = build_index(assemblies, "assembly_id")
    component_lookup = build_index(components, "component_id")

    # BOM indexes
    bom_by_component = defaultdict(list)
    bom_by_assembly = defaultdict(list)

    for line in bom_lines:
        bom_by_component[line["component_id"]].append(line)
        bom_by_assembly[line["assembly_id"]].append(line)

    # Test indexes
    tests_by_assembly = defaultdict(list)
    tests_by_class = defaultdict(list)

    for test in tests:

        if test["applies_to_assembly_id"]:
            tests_by_assembly[
                test["applies_to_assembly_id"]
            ].append(test)

        if test["applies_to_component_class"]:
            tests_by_class[
                test["applies_to_component_class"]
            ].append(test)

    # Document indexes
    documents_by_assembly = defaultdict(list)
    documents_by_class = defaultdict(list)

    for document in documents:

        if document["linked_assembly_id"]:
            documents_by_assembly[
                document["linked_assembly_id"]
            ].append(document)

        if document["linked_component_class"]:
            documents_by_class[
                document["linked_component_class"]
            ].append(document)

    # Return centralized data access object
    return {
        "products": products,
        "assemblies": assemblies,
        "components": components,
        "bom_lines": bom_lines,
        "tests": tests,
        "documents": documents,

        "product_lookup": product_lookup,
        "assembly_lookup": assembly_lookup,
        "component_lookup": component_lookup,

        "bom_by_component": dict(bom_by_component),
        "bom_by_assembly": dict(bom_by_assembly),

        "tests_by_assembly": dict(tests_by_assembly),
        "tests_by_class": dict(tests_by_class),

        "documents_by_assembly": dict(documents_by_assembly),
        "documents_by_class": dict(documents_by_class)
    }
