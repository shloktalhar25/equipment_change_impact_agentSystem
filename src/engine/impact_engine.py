from src.engine.bom_traversal import (
    find_directly_affected_assemblies,
    find_parent_assemblies
)

from src.engine.lineage import find_affected_products
from src.engine.test_impact import find_affected_tests
from src.engine.document_impact import find_affected_documents


VALID_CHANGE_TYPES = {
    "replace_part",
    "remove_part",
    "new_supplier_same_spec"
}


def analyze_change(component_id, change_type, data):

    if change_type not in VALID_CHANGE_TYPES:
        raise ValueError(f"Unsupported change type: {change_type}")

    if component_id not in data["component_lookup"]:
        raise ValueError(f"Unknown component: {component_id}")

    # 1. Get changed component details
    component = data["component_lookup"][component_id]
    component_class = component["class"]

    warnings = []

    # 2. Find direct BOM impact
    direct_impact = find_directly_affected_assemblies(
        component_id, data, warnings=warnings
    )

    # 3. Traverse parent assemblies
    affected_assemblies = find_parent_assemblies(
        direct_impact, data, warnings=warnings
    )

    # 4. Find affected products
    affected_products = find_affected_products(
        affected_assemblies, data, warnings=warnings
    )

    # 5. Find affected tests
    affected_tests = find_affected_tests(
        affected_assemblies,
        component_class,
        change_type,
        data
    )

    # 6. Find affected documents
    affected_documents = find_affected_documents(
        affected_assemblies,
        component_class,
        change_type,
        data
    )

    return {
        "changed_component": component,
        "change_type": change_type,
        "affected_assemblies": list(affected_assemblies.values()),
        "affected_products": list(affected_products.values()),
        "affected_tests": affected_tests,
        "affected_documents": affected_documents,
        "data_quality_warnings": warnings
    }