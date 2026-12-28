import json
import pytest

from src.api.approvals import (
    build_approval_summary,
    get_approval_history,
    get_eligible_change_items,
    record_item_decision,
)


def _sample_report():
    return {
        "request_id": "CR-TEST",
        "review_status": "pending",
        "impact": {
            "affected_assemblies": [
                {"assembly_id": "A-003", "impact_type": "direct", "evidence": [{"source_id": "BOM-0014"}]},
                {"assembly_id": "A-002", "impact_type": "parent", "evidence": [{"source_id": "A-003"}]},
            ],
            "affected_products": [
                {"product_id": "P-001", "product_name": "Spectrometer", "evidence": [{"source_id": "A-003"}]},
            ],
            "affected_tests": [
                {"test_id": "TEST-005", "name": "Electrical Test 5", "evidence": [{"source_id": "TEST-005"}]},
            ],
            "affected_documents": [
                {"doc_id": "DOC-001", "title": "Supplier Qualification 1", "evidence": [{"source_id": "DOC-001"}]},
            ],
        },
    }


def test_initial_pending_status():
    report = _sample_report()
    summary = build_approval_summary(report)
    assert summary["counts"]["total"] == 5
    assert summary["counts"]["pending"] == 5
    assert summary["counts"]["approved"] == 0
    assert summary["counts"]["rejected"] == 0
    assert all(item["status"] == "Pending" for item in summary["items"])


def test_successful_approval_and_rejection():
    report = _sample_report()

    res_app = record_item_decision(report, "assemblies", "A-003", "Approved", "Alice Smith", "BOM verified")
    assert res_app["item"]["status"] == "Approved"
    assert res_app["item"]["engineer_name"] == "Alice Smith"
    assert res_app["item"]["comments"] == "BOM verified"
    assert res_app["item"]["updated_at"]
    assert res_app["history_entry"]["request_id"] == "CR-TEST"

    res_rej = record_item_decision(report, "tests", "TEST-005", "Rejected", "Bob Lee", "Out of scope")
    assert res_rej["item"]["status"] == "Rejected"
    assert res_rej["item"]["engineer_name"] == "Bob Lee"


def test_missing_engineer_name_rejected():
    report = _sample_report()
    with pytest.raises(ValueError, match="Engineer name"):
        record_item_decision(report, "assemblies", "A-003", "Approved", "   ")
    with pytest.raises(ValueError, match="Engineer name"):
        record_item_decision(report, "assemblies", "A-003", "Rejected", "")


def test_approval_history_preserved_across_repeated_decisions():
    report = _sample_report()
    record_item_decision(report, "assemblies", "A-003", "Approved", "Alice", "Initial ok")
    record_item_decision(report, "assemblies", "A-003", "Rejected", "Bob", "Found issue")
    record_item_decision(report, "assemblies", "A-003", "Approved", "Alice", "Re-verified")

    history = get_approval_history(report)
    assert history["total_events"] == 3
    transitions = [(h["previous_status"], h["decision"], h["engineer_name"]) for h in history["history"]]
    assert transitions == [
        ("Pending", "Approved", "Alice"),
        ("Approved", "Rejected", "Bob"),
        ("Rejected", "Approved", "Alice"),
    ]


def test_only_approved_items_eligible_for_change_record():
    report = _sample_report()
    record_item_decision(report, "assemblies", "A-003", "Approved", "Alice")
    record_item_decision(report, "tests", "TEST-005", "Rejected", "Bob")
    # Remaining 3 items (A-002, P-001, DOC-001) stay Pending

    eligible = get_eligible_change_items(report)
    assert eligible["total_eligible"] == 1
    assert [(i["record_type"], i["record_id"]) for i in eligible["eligible_items"]] == [("assemblies", "A-003")]


def test_api_approval_endpoints_persistence(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import src.api.main as api_main

    report = _sample_report()
    report_path = tmp_path / "CR-TEST.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")

    monkeypatch.setattr(api_main, "REPORTS_DIR", tmp_path)
    monkeypatch.setattr(api_main, "get_or_generate_report", lambda rid: json.loads((tmp_path / f"{rid}.json").read_text(encoding="utf-8")))

    client = TestClient(api_main.app)

    r_init = client.get("/api/reports/CR-TEST/approvals")
    assert r_init.status_code == 200
    assert r_init.json()["counts"]["pending"] == 5

    r_bad = client.post("/api/reports/CR-TEST/approvals/assemblies/A-003/approve", json={"engineer_name": "  "})
    assert r_bad.status_code == 422

    r_ok = client.post("/api/reports/CR-TEST/approvals/assemblies/A-003/approve", json={"engineer_name": "Alice", "comments": "LGTM"})
    assert r_ok.status_code == 200
    assert r_ok.json()["item"]["status"] == "Approved"

    r_elig = client.get("/api/reports/CR-TEST/approvals/eligible")
    assert r_elig.status_code == 200
    assert r_elig.json()["total_eligible"] == 1

    r_hist = client.get("/api/reports/CR-TEST/approvals/history")
    assert r_hist.status_code == 200
    assert r_hist.json()["total_events"] == 1
