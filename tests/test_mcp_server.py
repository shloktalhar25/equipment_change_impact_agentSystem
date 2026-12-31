from src.mcp_server import (
    analyze_change_impact,
    find_documents,
    find_tests,
    get_bom,
    get_parents,
)


def test_mcp_analyze_change_impact_cr001():
    result = analyze_change_impact("COMP-001", "replace_part")
    assert len(result["affected_assemblies"]) == 12
    assert len(result["affected_products"]) == 3
    assert len(result["affected_tests"]) == 19
    assert len(result["affected_documents"]) == 18


def test_mcp_individual_tools():
    direct = get_bom("COMP-001")
    direct_ids = [a["assembly_id"] for a in direct]
    assert len(direct_ids) == 6

    all_asms = get_parents(direct_ids)
    all_ids = [a["assembly_id"] for a in all_asms]
    assert len(all_ids) == 12

    tests = find_tests(all_ids, "capacitor", "replace_part")
    assert len(tests) == 19

    docs = find_documents(all_ids, "capacitor", "replace_part")
    assert len(docs) == 18
