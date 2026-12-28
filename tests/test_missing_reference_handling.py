from src.engine.impact_engine import analyze_change


def _base_data():
    return {
        "component_lookup": {
            "COMP-1": {"component_id": "COMP-1", "part_number": "R-1", "class": "resistor", "supplier": "S-A"},
        },
        "assembly_lookup": {},
        "product_lookup": {},
        "bom_by_component": {},
        "tests_by_assembly": {},
        "tests_by_class": {},
        "documents_by_assembly": {},
        "documents_by_class": {
            "resistor": [{"doc_id": "DOC-1", "title": "Resistor Spec", "type": "assembly_instruction", "linked_assembly_id": "", "linked_component_class": "resistor"}],
        },
    }


def test_dangling_parent_assembly_preserves_valid_impact_and_warns():
    data = _base_data()
    data["product_lookup"]["P-1"] = {"product_id": "P-1", "name": "Prod 1"}
    data["assembly_lookup"]["A-1"] = {"assembly_id": "A-1", "product_id": "P-1", "parent_assembly_id": "A-999", "name": "Board 1"}
    data["bom_by_component"]["COMP-1"] = [{"bom_line_id": "BOM-1", "assembly_id": "A-1", "component_id": "COMP-1", "ref_designator": "R1", "qty": "1"}]

    result = analyze_change("COMP-1", "replace_part", data)

    assert [a["assembly_id"] for a in result["affected_assemblies"]] == ["A-1"]
    assert [p["product_id"] for p in result["affected_products"]] == ["P-1"]
    assert [d["doc_id"] for d in result["affected_documents"]] == ["DOC-1"]
    assert any("A-999" in w and "A-1" in w for w in result["data_quality_warnings"])


def test_dangling_product_preserves_assembly_and_warns():
    data = _base_data()
    data["assembly_lookup"]["A-2"] = {"assembly_id": "A-2", "product_id": "P-999", "parent_assembly_id": "", "name": "Board 2"}
    data["bom_by_component"]["COMP-1"] = [{"bom_line_id": "BOM-2", "assembly_id": "A-2", "component_id": "COMP-1", "ref_designator": "R2", "qty": "1"}]

    result = analyze_change("COMP-1", "replace_part", data)

    assert [a["assembly_id"] for a in result["affected_assemblies"]] == ["A-2"]
    assert result["affected_products"] == []
    assert [d["doc_id"] for d in result["affected_documents"]] == ["DOC-1"]
    assert any("P-999" in w and "A-2" in w for w in result["data_quality_warnings"])


def test_dangling_bom_assembly_skips_missing_assembly_and_warns():
    data = _base_data()
    data["bom_by_component"]["COMP-1"] = [{"bom_line_id": "BOM-3", "assembly_id": "A-998", "component_id": "COMP-1", "ref_designator": "R3", "qty": "1"}]

    result = analyze_change("COMP-1", "replace_part", data)

    assert result["affected_assemblies"] == []
    assert result["affected_products"] == []
    assert [d["doc_id"] for d in result["affected_documents"]] == ["DOC-1"]
    assert any("A-998" in w and "BOM-3" in w for w in result["data_quality_warnings"])
