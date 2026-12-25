
from src.engine.data_loader import load_engine_data


def test_data_loader():

    data = load_engine_data()

    assert len(data["products"]) == 3
    assert len(data["assemblies"]) == 20
    assert len(data["components"]) == 150

    assert len(data["tests"]) == 40
    assert len(data["documents"]) == 40

    # Verify shared capacitor
    shared_usage = data["bom_by_component"]["COMP-001"]

    assert len(shared_usage) == 6

    affected_boards = {
        line["assembly_id"]
        for line in shared_usage
    }

    assert len(affected_boards) == 6


def test_lookup_dictionaries():

    data = load_engine_data()

    assert "COMP-001" in data["component_lookup"]
    assert "A-003" in data["assembly_lookup"]
    assert "P-001" in data["product_lookup"]
