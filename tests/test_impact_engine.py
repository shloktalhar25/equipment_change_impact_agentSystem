from src.engine.data_loader import load_engine_data
from src.engine.impact_engine import analyze_change


def test_complete_replacement_impact():

    data = load_engine_data()

    result = analyze_change(
        component_id="COMP-001",
        change_type="replace_part",
        data=data
    )

    assert len(result["affected_assemblies"]) == 12
    assert len(result["affected_products"]) == 3
    assert len(result["affected_tests"]) > 0
    assert len(result["affected_documents"]) > 0


def test_complete_supplier_change_impact():

    data = load_engine_data()

    result = analyze_change(
        component_id="COMP-001",
        change_type="new_supplier_same_spec",
        data=data
    )

    assert len(result["affected_assemblies"]) == 12

    assert all(
        test["type"] == "incoming_inspection"
        for test in result["affected_tests"]
    )

    assert all(
        document["type"] == "supplier_qualification"
        for document in result["affected_documents"]
    )


def test_invalid_change_type():

    data = load_engine_data()

    try:
        analyze_change("COMP-001", "invalid_change", data)
        assert False, "Expected ValueError"
    except ValueError:
        assert True