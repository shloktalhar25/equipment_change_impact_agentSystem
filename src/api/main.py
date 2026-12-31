
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.agent.explanation_agent import (
    generate_explanation,
    generate_item_explanations,
    generate_engineering_suggestions
)
from src.api.approvals import (
    build_approval_summary,
    ensure_approvals_initialized,
    get_approval_history,
    get_eligible_change_items,
    record_item_decision,
)
from src.api.pdf_generator import generate_approvals_pdf, generate_pdf

from src.engine.data_loader import load_engine_data
from src.engine.impact_engine import analyze_change
from src.engine.lineage import build_lineage_graph


BASE_DIR = Path(__file__).resolve().parents[2]

RESULTS_PATH = BASE_DIR / "data" / "generated" / "impact_results.json"

REPORTS_DIR = BASE_DIR / "data" / "generated" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


app = FastAPI(
    title="Engineering Change Impact Analysis API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


def load_impact_results():
    with open(RESULTS_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def get_or_generate_report(request_id: str):
    report_path = REPORTS_DIR / f"{request_id}.json"

    # Reuse cached or custom-generated report if complete.
    if report_path.exists():
        with open(report_path, "r", encoding="utf-8") as file:
            cached_report = json.load(file)

        if (
            "impact" in cached_report
            and "item_explanations" in cached_report
            and "token_usage" in cached_report
        ):
            ensure_approvals_initialized(cached_report)
            return cached_report

    results = load_impact_results()

    selected_report = next(
        (
            item for item in results
            if item["request_id"] == request_id
        ),
        None
    )

    if selected_report is None:
        raise HTTPException(
            status_code=404,
            detail="Change request not found"
        )

    # Generate overall AI explanation.
    explanation = generate_explanation(selected_report)

    # Generate individual explanations for affected records.
    item_explanations = generate_item_explanations(selected_report)

    report = {
        "request_id": request_id,
        "change_type": selected_report["change_type"],
        "description": selected_report["description"],
        "impact": selected_report["impact"],
        "explanation": explanation,
        "item_explanations": item_explanations,
        "review_status": "pending",
        "token_usage": {
            "overall_explanation": explanation.get("token_usage", {}),
            "item_explanations": item_explanations.get("token_usage", {}),
            "engineering_suggestions": {}
        },
    }

    # Persist the complete report.
    ensure_approvals_initialized(report)
    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    return report


class ApprovalDecisionRequest(BaseModel):
    engineer_name: str = Field(..., min_length=1, description="Mandatory engineer name")
    comments: str | None = Field(default=None, description="Optional review comments")


def _save_report(request_id: str, report: dict):
    report_path = REPORTS_DIR / f"{request_id}.json"
    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)


def _apply_decision(request_id: str, record_type: str, record_id: str, decision: str, payload: ApprovalDecisionRequest):
    report = get_or_generate_report(request_id)
    try:
        result = record_item_decision(
            report=report,
            record_type=record_type,
            record_id=record_id,
            decision=decision,
            engineer_name=payload.engineer_name,
            comments=payload.comments,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))
    except KeyError as err:
        raise HTTPException(status_code=404, detail=str(err))

    _save_report(request_id, report)
    return result


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Engineering Change Impact Analysis"
    }


@app.get("/api/components")
def list_components():
    data = load_engine_data()
    return {"components": data["components"]}


class CustomChangeRequest(BaseModel):
    request_id: str | None = Field(default=None, description="Optional custom CR ID")
    change_type: str = Field(..., description="replace_part or new_supplier_same_spec")
    existing_component_id: str = Field(..., description="Existing component ID")
    proposed_component_id: str | None = Field(default=None, description="Proposed replacement component ID")
    existing_supplier: str | None = Field(default=None, description="Existing supplier/manufacturer")
    proposed_supplier: str | None = Field(default=None, description="Proposed supplier/manufacturer")
    spec_unchanged_confirmed: bool = Field(default=False, description="Confirmation that spec is unchanged")
    change_reason: str = Field(..., description="Reason for engineering change")


def validate_custom_change_request(payload: CustomChangeRequest, data: dict) -> dict:
    """Validate explicit existing vs proposed change request fields."""
    comp_lookup = data["component_lookup"]
    existing_id = (payload.existing_component_id or "").strip()
    if not existing_id or existing_id not in comp_lookup:
        raise ValueError(f"Unknown or missing existing_component_id: '{existing_id}'")

    reason = (payload.change_reason or "").strip()
    if not reason:
        raise ValueError("change_reason is mandatory and cannot be empty.")

    existing_comp = comp_lookup[existing_id]

    if payload.change_type == "replace_part":
        proposed_id = (payload.proposed_component_id or "").strip()
        if not proposed_id or proposed_id not in comp_lookup:
            raise ValueError(f"Unknown or missing proposed_component_id: '{proposed_id}'")
        if proposed_id == existing_id:
            raise ValueError("proposed_component_id cannot be the same as existing_component_id.")
        proposed_comp = comp_lookup[proposed_id]
        return {
            "existing_component": existing_comp,
            "proposed_component_id": proposed_id,
            "proposed_part_number": proposed_comp["part_number"],
            "existing_supplier": existing_comp.get("supplier"),
            "proposed_supplier": proposed_comp.get("supplier"),
            "spec_unchanged_confirmed": False,
            "change_reason": reason,
        }

    if payload.change_type == "new_supplier_same_spec":
        existing_sup = (payload.existing_supplier or "").strip()
        proposed_sup = (payload.proposed_supplier or "").strip()
        if not existing_sup:
            raise ValueError("existing_supplier is mandatory for new_supplier_same_spec.")
        if not proposed_sup:
            raise ValueError("proposed_supplier is mandatory for new_supplier_same_spec.")
        if not payload.spec_unchanged_confirmed:
            raise ValueError("spec_unchanged_confirmed must be true for new_supplier_same_spec.")
        return {
            "existing_component": existing_comp,
            "proposed_component_id": None,
            "proposed_part_number": None,
            "existing_supplier": existing_sup,
            "proposed_supplier": proposed_sup,
            "spec_unchanged_confirmed": True,
            "change_reason": reason,
        }

    raise ValueError(f"Unsupported change_type: '{payload.change_type}'. Must be 'replace_part' or 'new_supplier_same_spec'.")


@app.post("/api/reports/analyze")
def analyze_custom_change(payload: CustomChangeRequest):
    data = load_engine_data()
    try:
        change_def = validate_custom_change_request(payload, data)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))

    impact = analyze_change(
        component_id=change_def["existing_component"]["component_id"],
        change_type=payload.change_type,
        data=data,
    )

    request_id = (payload.request_id or "").strip() or f"CR-CUSTOM-{change_def['existing_component']['component_id']}"
    report_input = {
        "request_id": request_id,
        "change_type": payload.change_type,
        "description": change_def["change_reason"],
        "change_reason": change_def["change_reason"],
        "changed_component": impact["changed_component"],
        "replacement_component_id": change_def["proposed_component_id"],
        "replacement_part_number": change_def["proposed_part_number"],
        "existing_supplier": change_def["existing_supplier"],
        "new_supplier": change_def["proposed_supplier"],
        "spec_unchanged_confirmed": change_def["spec_unchanged_confirmed"],
        "change_definition": change_def,
        "impact": impact,
    }

    explanation = generate_explanation(report_input)
    item_explanations = generate_item_explanations(report_input)

    report = {
        **report_input,
        "explanation": explanation,
        "item_explanations": item_explanations,
        "review_status": "pending",
        "token_usage": {
            "overall_explanation": explanation.get("token_usage", {}),
            "item_explanations": item_explanations.get("token_usage", {}),
            "engineering_suggestions": {},
        },
    }
    ensure_approvals_initialized(report)
    _save_report(request_id, report)
    return report


@app.get("/api/reports/{request_id}")
def generate_report(request_id: str):
    try:
        return get_or_generate_report(request_id)

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Report generation failed: {str(error)}"
        )
@app.get("/api/reports/{request_id}/suggestions")
def get_engineering_suggestions(request_id: str):
    try:
        report = get_or_generate_report(request_id)

        # Reuse previously generated suggestions
        if "engineering_suggestions" in report:
            return report["engineering_suggestions"]

        suggestions = generate_engineering_suggestions(report)
        report["token_usage"]["engineering_suggestions"] = (
            suggestions.get("token_usage", {})
        )

        # Cache suggestions in the existing report JSON
        report["engineering_suggestions"] = suggestions

        report_path = REPORTS_DIR / f"{request_id}.json"

        with open(report_path, "w", encoding="utf-8") as file:
            json.dump(report, file, indent=2)

        return suggestions

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Suggestion generation failed: {str(error)}"
        )

@app.get("/api/reports/{request_id}/pdf")
def download_report_pdf(request_id: str):
    try:
        report = get_or_generate_report(request_id)

        pdf_buffer = generate_pdf(report)

        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="{request_id}_impact_report.pdf"'
                )
            }
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"PDF generation failed: {str(error)}"
        )
@app.get("/api/reports/{request_id}/lineage")
def get_report_lineage(request_id: str):

    try:
        report_path = REPORTS_DIR / f"{request_id}.json"
        selected_report = None
        if report_path.exists():
            with open(report_path, "r", encoding="utf-8") as file:
                selected_report = json.load(file)
        else:
            results = load_impact_results()
            selected_report = next(
                (
                    item for item in results
                    if item["request_id"] == request_id
                ),
                None
            )

        if selected_report is None:
            raise HTTPException(
                status_code=404,
                detail="Change request not found"
            )

        impact = selected_report["impact"]

        # Convert affected assembly and product lists into dictionaries.
        affected_assemblies = {
            item["assembly_id"]: item
            for item in impact["affected_assemblies"]
        }

        affected_products = {
            item["product_id"]: item
            for item in impact["affected_products"]
        }

        # Load source engineering data.
        data = load_engine_data()

        # Build deterministic lineage graph.
        graph = build_lineage_graph(
            component_id=impact["changed_component"]["component_id"],
            affected_assemblies=affected_assemblies,
            affected_products=affected_products,
            data=data
        )

        return {
            "request_id": request_id,
            "changed_component": impact["changed_component"],
            "graph": graph,
            "summary": {
                "total_nodes": len(graph["nodes"]),
                "total_edges": len(graph["edges"])
            }
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Lineage generation failed: {str(error)}"
        )


@app.get("/api/reports/{request_id}/approvals")
def get_report_approvals(request_id: str):
    report = get_or_generate_report(request_id)
    return build_approval_summary(report)


@app.post("/api/reports/{request_id}/approvals/{record_type}/{record_id}/approve")
def approve_impact_item(
    request_id: str,
    record_type: str,
    record_id: str,
    payload: ApprovalDecisionRequest,
):
    return _apply_decision(request_id, record_type, record_id, "Approved", payload)


@app.post("/api/reports/{request_id}/approvals/{record_type}/{record_id}/reject")
def reject_impact_item(
    request_id: str,
    record_type: str,
    record_id: str,
    payload: ApprovalDecisionRequest,
):
    return _apply_decision(request_id, record_type, record_id, "Rejected", payload)


@app.get("/api/reports/{request_id}/approvals/history")
def get_report_approval_history(request_id: str):
    report = get_or_generate_report(request_id)
    return get_approval_history(report)


@app.get("/api/reports/{request_id}/approvals/eligible")
def get_report_eligible_items(request_id: str):
    report = get_or_generate_report(request_id)
    return get_eligible_change_items(report)


@app.get("/api/reports/{request_id}/approvals/pdf")
def download_approvals_pdf(request_id: str):
    report = get_or_generate_report(request_id)
    ensure_approvals_initialized(report)
    pdf_buffer = generate_approvals_pdf(report)
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{request_id}_approvals_audit.pdf"'
            )
        },
    )