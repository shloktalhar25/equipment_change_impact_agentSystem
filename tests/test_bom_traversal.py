from src.engine.data_loader import load_engine_data
from src.engine.bom_traversal import (
    find_directly_affected_assemblies,
    find_parent_assemblies
)


def test_direct_impact():

    data = load_engine_data()

    affected = find_directly_affected_assemblies(
        "COMP-001", data
    )

    assert len(affected) == 6


def test_parent_traversal():

    data = load_engine_data()

    direct = find_directly_affected_assemblies(
        "COMP-001", data
    )

    affected = find_parent_assemblies(direct, data)

    assert len(affected) == 12

    assert "A-001" in affected
    assert "A-007" in affected
    assert "A-014" in affected