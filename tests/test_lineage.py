from src.engine.data_loader import load_engine_data
from src.engine.bom_traversal import (
    find_directly_affected_assemblies,
    find_parent_assemblies
)
from src.engine.lineage import find_affected_products


def test_affected_products():

    data = load_engine_data()

    direct = find_directly_affected_assemblies("COMP-001", data)
    affected = find_parent_assemblies(direct, data)

    products = find_affected_products(affected, data)

    assert len(products) == 3

    assert "P-001" in products
    assert "P-002" in products
    assert "P-003" in products

    assert len(products["P-001"]["affected_assemblies"]) == 4
    assert len(products["P-002"]["affected_assemblies"]) == 4
    assert len(products["P-003"]["affected_assemblies"]) == 4