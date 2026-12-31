from fastapi.testclient import TestClient

import src.api.main as api_main


def _stub_explanation(report):
    return {
        "executive_summary": f"Summary for {report.get('request_id')}",
        "change_overview": "Overview",
        "assembly_analysis": "Assembly analysis",
        "product_analysis": "Product analysis",
        "test_analysis": "Test analysis",
        "document_analysis": "Document analysis",
        "limitations": ["POC synthetic data"],
        "engineer_review_required": True,
        "token_usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
    }


def _stub_item_explanations(report):
    return {
        "total_items": 0,
        "total_batches": 0,
        "explanations": [],
        "token_usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10},
    }


def _stub_suggestions(report):
    return {
        "total_suggestions": 1,
        "suggestions": [
            {
                "title": "Review impacted BOMs",
                "action": "Inspect affected assemblies",
                "reason": "Component change",
                "priority": "high",
                "related_record_ids": [report["impact"]["changed_component"]["component_id"]],
            }
        ],
        "token_usage": {"prompt_tokens": 8, "completion_tokens": 8, "total_tokens": 16},
    }


def _verify_downstream_endpoints(client, request_id):
    # 1. Lineage
    r_lin = client.get(f"/api/reports/{request_id}/lineage")
    assert r_lin.status_code == 200
    lin_data = r_lin.json()
    assert lin_data["request_id"] == request_id
    assert lin_data["summary"]["total_nodes"] > 0

    # 2. Suggestions
    r_sug = client.get(f"/api/reports/{request_id}/suggestions")
    assert r_sug.status_code == 200
    assert r_sug.json()["total_suggestions"] == 1

    # 3. Approvals initial state
    r_app = client.get(f"/api/reports/{request_id}/approvals")
    assert r_app.status_code == 200
    items = r_app.json()["items"]
    assert len(items) > 0
    assert all(i["status"] == "Pending" for i in items)

    first = items[0]
    rtype, rid = first["record_type"], first["record_id"]

    # 4. Approve first item
    r_ok = client.post(
        f"/api/reports/{request_id}/approvals/{rtype}/{rid}/approve",
        json={"engineer_name": "Alice", "comments": "Verified"},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["item"]["status"] == "Approved"

    # 5. Reject second item if available
    if len(items) > 1:
        second = items[1]
        r_rej = client.post(
            f"/api/reports/{request_id}/approvals/{second['record_type']}/{second['record_id']}/reject",
            json={"engineer_name": "Bob", "comments": "Needs rework"},
        )
        assert r_rej.status_code == 200
        assert r_rej.json()["item"]["status"] == "Rejected"

    # 6. History & Eligible
    r_hist = client.get(f"/api/reports/{request_id}/approvals/history")
    assert r_hist.status_code == 200
    assert r_hist.json()["total_events"] >= 1

    r_elig = client.get(f"/api/reports/{request_id}/approvals/eligible")
    assert r_elig.status_code == 200
    assert r_elig.json()["total_eligible"] == 1
    assert r_elig.json()["eligible_items"][0]["record_id"] == rid


def test_predefined_and_custom_workflows_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(api_main, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(api_main, "generate_explanation", _stub_explanation)
    monkeypatch.setattr(api_main, "generate_item_explanations", _stub_item_explanations)
    monkeypatch.setattr(api_main, "generate_engineering_suggestions", _stub_suggestions)

    client = TestClient(api_main.app)

    # 1. Predefined CR-001
    r_cr1 = client.get("/api/reports/CR-001")
    assert r_cr1.status_code == 200
    _verify_downstream_endpoints(client, "CR-001")

    # 2. Custom replace_part
    r_rep = client.post(
        "/api/reports/analyze",
        json={
            "request_id": "CR-CUSTOM-REP-1",
            "change_type": "replace_part",
            "existing_component_id": "COMP-001",
            "proposed_component_id": "COMP-018",
            "change_reason": "EOL replacement",
        },
    )
    assert r_rep.status_code == 200
    assert r_rep.json()["request_id"] == "CR-CUSTOM-REP-1"
    _verify_downstream_endpoints(client, "CR-CUSTOM-REP-1")

    # 3. Custom new_supplier_same_spec
    r_sup = client.post(
        "/api/reports/analyze",
        json={
            "request_id": "CR-CUSTOM-SUP-1",
            "change_type": "new_supplier_same_spec",
            "existing_component_id": "COMP-120",
            "existing_supplier": "Supplier-C",
            "proposed_supplier": "Supplier-Z",
            "spec_unchanged_confirmed": True,
            "change_reason": "Second source qualification",
        },
    )
    assert r_sup.status_code == 200
    assert r_sup.json()["request_id"] == "CR-CUSTOM-SUP-1"
    _verify_downstream_endpoints(client, "CR-CUSTOM-SUP-1")
