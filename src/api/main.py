
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from src.agent.explanation_agent import (
    generate_explanation,
    generate_item_explanations,
    generate_engineering_suggestions
)
from src.api.pdf_generator import generate_pdf

from src.engine.data_loader import load_engine_data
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

    report_path = REPORTS_DIR / f"{request_id}.json"

    # Reuse cached report only if item explanations are available.
    if report_path.exists():
        with open(report_path, "r", encoding="utf-8") as file:
            cached_report = json.load(file)

        if (
            "item_explanations" in cached_report
            and "token_usage" in cached_report
        ):
            return cached_report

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
    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    return report


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Engineering Change Impact Analysis"
    }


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