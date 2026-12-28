"""Engineer approval and append-only audit trail helpers.

Note: For this POC, engineer identity is supplied as a non-empty string
without authentication. Production deployments must enforce authenticated
engineer identity (e.g., SSO/JWT) and role-based authorization.
"""

from datetime import datetime, timezone

VALID_STATUSES = ("Pending", "Approved", "Rejected")

CATEGORY_CONFIG = {
    "assemblies": ("affected_assemblies", "assembly_id"),
    "products": ("affected_products", "product_id"),
    "tests": ("affected_tests", "test_id"),
    "documents": ("affected_documents", "doc_id"),
}


def _extract_source_ids(record):
    return [
        ev["source_id"]
        for ev in record.get("evidence", [])
        if isinstance(ev, dict) and ev.get("source_id")
    ]


def _extract_name(category, record, record_id):
    if category == "products":
        return record.get("product_name") or record_id
    if category == "tests":
        return record.get("name") or record_id
    if category == "documents":
        return record.get("title") or record_id
    return record_id


def ensure_approvals_initialized(report):
    """Ensure report['approvals'] exists with every impact item initialized to Pending."""
    impact = report.get("impact", {})
    approvals = report.setdefault("approvals", {})
    items = approvals.setdefault("items", {})
    approvals.setdefault("history", [])

    for category, (impact_key, id_field) in CATEGORY_CONFIG.items():
        for record in impact.get(impact_key, []):
            record_id = record[id_field]
            item_key = f"{category}:{record_id}"
            if item_key not in items:
                items[item_key] = {
                    "record_type": category,
                    "record_id": record_id,
                    "name": _extract_name(category, record, record_id),
                    "source_evidence_ids": _extract_source_ids(record),
                    "status": "Pending",
                    "engineer_name": None,
                    "comments": None,
                    "updated_at": None,
                }

    return approvals


def build_approval_summary(report):
    approvals = ensure_approvals_initialized(report)
    items_list = list(approvals["items"].values())
    counts = {
        "total": len(items_list),
        "pending": sum(1 for i in items_list if i["status"] == "Pending"),
        "approved": sum(1 for i in items_list if i["status"] == "Approved"),
        "rejected": sum(1 for i in items_list if i["status"] == "Rejected"),
    }
    return {
        "request_id": report["request_id"],
        "review_status": report.get("review_status", "pending"),
        "counts": counts,
        "items": items_list,
        "history_count": len(approvals["history"]),
    }


def record_item_decision(report, record_type, record_id, decision, engineer_name, comments=None):
    """Validate and record an engineer's explicit Approved/Rejected decision."""
    if decision not in ("Approved", "Rejected"):
        raise ValueError(f"Invalid decision: {decision}. Must be 'Approved' or 'Rejected'.")

    if not isinstance(engineer_name, str) or not engineer_name.strip():
        raise ValueError("Engineer name is mandatory and cannot be empty.")

    if record_type not in CATEGORY_CONFIG:
        raise ValueError(f"Invalid record_type: {record_type}")

    approvals = ensure_approvals_initialized(report)
    item_key = f"{record_type}:{record_id}"

    if item_key not in approvals["items"]:
        raise KeyError(f"Impact item not found: {item_key}")

    clean_engineer = engineer_name.strip()
    clean_comments = comments.strip() if isinstance(comments, str) and comments.strip() else None
    timestamp = datetime.now(timezone.utc).isoformat()

    item = approvals["items"][item_key]
    previous_status = item["status"]

    item["status"] = decision
    item["engineer_name"] = clean_engineer
    item["comments"] = clean_comments
    item["updated_at"] = timestamp

    history_entry = {
        "history_id": len(approvals["history"]) + 1,
        "request_id": report["request_id"],
        "record_type": record_type,
        "record_id": record_id,
        "previous_status": previous_status,
        "decision": decision,
        "engineer_name": clean_engineer,
        "comments": clean_comments,
        "timestamp": timestamp,
    }
    approvals["history"].append(history_entry)

    # Update top-level review_status based on current item states
    all_statuses = {i["status"] for i in approvals["items"].values()}
    if all_statuses == {"Approved"}:
        report["review_status"] = "approved"
    elif all_statuses == {"Pending"}:
        report["review_status"] = "pending"
    else:
        report["review_status"] = "in_review"

    return {
        "item": item,
        "history_entry": history_entry,
        "review_status": report["review_status"],
    }


def get_approval_history(report):
    approvals = ensure_approvals_initialized(report)
    return {
        "request_id": report["request_id"],
        "total_events": len(approvals["history"]),
        "history": list(approvals["history"]),
    }


def get_eligible_change_items(report):
    """Return only Approved items eligible for an engineering change record."""
    approvals = ensure_approvals_initialized(report)
    approved_items = [
        item for item in approvals["items"].values()
        if item["status"] == "Approved"
    ]
    return {
        "request_id": report["request_id"],
        "total_eligible": len(approved_items),
        "eligible_items": approved_items,
    }
