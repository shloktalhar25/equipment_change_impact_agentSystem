import pytest

from src.agent.explanation_agent import (
    _compact_batch_context,
    prepare_item_explanation_context,
    validate_item_explanations,
)


def _sample_report():
    return {
        "request_id": "CR-001",
        "change_type": "replace_part",
        "description": "Replace C-1001 with C-0018 on every board.",
        "replacement_component_id": "COMP-018",
        "replacement_part_number": "C-0018",
        "impact": {
            "changed_component": {
                "component_id": "COMP-001",
                "part_number": "C-1001",
                "class": "capacitor",
                "supplier": "Supplier-A",
            },
            "affected_assemblies": [
                {
                    "assembly_id": "A-003",
                    "impact_type": "direct",
                    "evidence": [
                        {
                            "source_type": "bom_line",
                            "source_id": "BOM-0014",
                            "assembly_id": "A-003",
                            "component_id": "COMP-001",
                        }
                    ],
                },
                {
                    "assembly_id": "A-002",
                    "impact_type": "parent",
                    "evidence": [
                        {
                            "source_type": "assembly",
                            "source_id": "A-003",
                            "relationship": "parent_child",
                            "child_assembly_id": "A-003",
                            "parent_assembly_id": "A-002",
                        }
                    ],
                },
            ],
            "affected_products": [
                {
                    "product_id": "P-001",
                    "product_name": "Spectrometer",
                    "affected_assemblies": ["A-003", "A-002"],
                    "evidence": [
                        {
                            "source_type": "assembly",
                            "source_id": "A-003",
                            "relationship": "belongs_to_product",
                            "product_id": "P-001",
                        }
                    ],
                }
            ],
            "affected_tests": [
                {
                    "test_id": "TEST-005",
                    "name": "Electrical Test 5",
                    "type": "electrical",
                    "applies_to_assembly_id": "A-003",
                    "evidence": [
                        {
                            "source_type": "test",
                            "source_id": "TEST-005",
                            "relationship": "applies_to_assembly",
                            "assembly_id": "A-003",
                        }
                    ],
                }
            ],
            "affected_documents": [
                {
                    "doc_id": "DOC-001",
                    "title": "Supplier Qualification 1",
                    "type": "supplier_qualification",
                    "linked_assembly_id": "A-003",
                    "evidence": [],
                }
            ],
        },
    }


def test_prepare_item_explanation_context_enriches_names_and_request():
    context = prepare_item_explanation_context(_sample_report())
    assert context["change_request"]["request_id"] == "CR-001"
    assert context["change_request"]["replacement_part_number"] == "C-0018"

    by_key = {(i["record_type"], i["record_id"]): i for i in context["affected_items"]}
    assert by_key[("assemblies", "A-003")]["record_details"]["assembly_name"] == "Spectrometer PCB 1-1"
    assert by_key[("tests", "TEST-005")]["record_details"]["applies_to_assembly_impact_type"] == "direct"


def test_validate_item_explanations_accepts_specific_and_insufficient_evidence():
    context = prepare_item_explanation_context(_sample_report())
    explanations = [
        {
            "record_type": "assemblies",
            "record_id": "A-003",
            "reason": "Assembly A-003 (Spectrometer PCB 1-1) is directly affected because BOM-0014 records COMP-001 (C-1001) for CR-001.",
            "cited_source_ids": ["BOM-0014"],
        },
        {
            "record_type": "assemblies",
            "record_id": "A-002",
            "reason": "Assembly A-002 (Spectrometer Module 1) is indirectly affected as parent of A-003 under CR-001.",
            "cited_source_ids": ["A-003"],
        },
        {
            "record_type": "products",
            "record_id": "P-001",
            "reason": "Product P-001 (Spectrometer) is indirectly affected because it includes A-003 under CR-001.",
            "cited_source_ids": ["A-003"],
        },
        {
            "record_type": "tests",
            "record_id": "TEST-005",
            "reason": "Test TEST-005 (Electrical Test 5) applies to directly affected assembly A-003 for CR-001.",
            "cited_source_ids": ["TEST-005"],
        },
        {
            "record_type": "documents",
            "record_id": "DOC-001",
            "reason": "Document DOC-001 (Supplier Qualification 1) has insufficient evidence in the report to confirm why it is affected.",
            "cited_source_ids": [],
        },
    ]
    validated = validate_item_explanations(explanations, context)
    assert len(validated) == 5


def test_validate_item_explanations_rejects_hallucinated_id():
    context = prepare_item_explanation_context(_sample_report())
    explanations = [
        {
            "record_type": "assemblies",
            "record_id": "A-003",
            "reason": "Assembly A-003 is affected because BOM-9999 and BOM-0014 reference COMP-001.",
            "cited_source_ids": ["BOM-0014"],
        },
        {
            "record_type": "assemblies",
            "record_id": "A-002",
            "reason": "Assembly A-002 is indirectly affected via A-003.",
            "cited_source_ids": ["A-003"],
        },
        {
            "record_type": "products",
            "record_id": "P-001",
            "reason": "Product P-001 includes A-003.",
            "cited_source_ids": ["A-003"],
        },
        {
            "record_type": "tests",
            "record_id": "TEST-005",
            "reason": "Test TEST-005 applies to A-003.",
            "cited_source_ids": ["TEST-005"],
        },
        {
            "record_type": "documents",
            "record_id": "DOC-001",
            "reason": "Document DOC-001 has insufficient evidence.",
            "cited_source_ids": [],
        },
    ]
    with pytest.raises(ValueError, match="unknown/unsupported IDs"):
        validate_item_explanations(explanations, context)


def test_compact_batch_context_preserves_source_ids_and_strips_empty_fields():
    context = prepare_item_explanation_context(_sample_report())
    compact = _compact_batch_context(context)
    by_key = {(i["record_type"], i["record_id"]): i for i in compact["affected_items"]}

    # Duplicate record_id removed from record_details, but assembly_name preserved
    assert "assembly_id" not in by_key[("assemblies", "A-003")]["record_details"]
    assert by_key[("assemblies", "A-003")]["record_details"]["assembly_name"] == "Spectrometer PCB 1-1"
    # BOM source_id preserved
    assert by_key[("assemblies", "A-003")]["evidence"][0]["source_id"] == "BOM-0014"
    # Product affected_assemblies omitted when evidence already carries assembly source_id
    assert "affected_assemblies" not in by_key[("products", "P-001")]["record_details"]
    assert by_key[("products", "P-001")]["evidence"][0]["source_id"] == "A-003"
    # Test source_id preserved
    assert by_key[("tests", "TEST-005")]["evidence"][0]["source_id"] == "TEST-005"


def test_validate_item_explanations_enriches_missing_request_id():
    context = prepare_item_explanation_context(_sample_report())
    explanations = [
        {
            "record_type": "assemblies",
            "record_id": "A-003",
            "reason": "Assembly A-003 (Spectrometer PCB 1-1) is directly affected because BOM-0014 lists COMP-001.",
            "cited_source_ids": ["BOM-0014"],
        },
        {
            "record_type": "assemblies",
            "record_id": "A-002",
            "reason": "Assembly A-002 (Spectrometer Module 1) is indirectly affected as parent of A-003.",
            "cited_source_ids": ["A-003"],
        },
        {
            "record_type": "products",
            "record_id": "P-001",
            "reason": "Product P-001 (Spectrometer) is indirectly affected because it includes A-003.",
            "cited_source_ids": ["A-003"],
        },
        {
            "record_type": "tests",
            "record_id": "TEST-005",
            "reason": "Test TEST-005 (Electrical Test 5) applies to directly affected assembly A-003.",
            "cited_source_ids": ["TEST-005"],
        },
        {
            "record_type": "documents",
            "record_id": "DOC-001",
            "reason": "Document DOC-001 has insufficient evidence in the report to confirm why it is affected.",
            "cited_source_ids": [],
        },
    ]
    validated = validate_item_explanations(explanations, context)
    assert all("CR-001" in item["reason"] for item in validated)
    a003 = next(i for i in validated if i["record_id"] == "A-003")
    assert a003["cited_source_ids"] == ["BOM-0014"]
    assert "BOM-0014" in a003["reason"]
