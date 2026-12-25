from src.engine.data_loader import load_engine_data
from src.engine.bom_traversal import (
    find_directly_affected_assemblies,
    find_parent_assemblies
)
from src.engine.document_impact import find_affected_documents


def test_replacement_document_impact():

    data = load_engine_data()

    direct = find_directly_affected_assemblies("COMP-001", data)
    affected = find_parent_assemblies(direct, data)

    component_class = data["component_lookup"]["COMP-001"]["class"]

    documents = find_affected_documents(
        affected,
        component_class,
        "replace_part",
        data
    )

    assert len(documents) > 0


def test_supplier_change_only_supplier_documents():

    data = load_engine_data()

    direct = find_directly_affected_assemblies("COMP-001", data)
    affected = find_parent_assemblies(direct, data)

    component_class = data["component_lookup"]["COMP-001"]["class"]

    documents = find_affected_documents(
        affected,
        component_class,
        "new_supplier_same_spec",
        data
    )

    assert len(documents) > 0

    assert all(
        document["type"] == "supplier_qualification"
        for document in documents
    )