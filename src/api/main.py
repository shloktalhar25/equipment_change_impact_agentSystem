
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from src.agent.explanation_agent import generate_explanation
from src.api.pdf_generator import generate_pdf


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

    # Reuse an existing generated report.
    if report_path.exists():
        with open(report_path, "r", encoding="utf-8") as file:
            return json.load(file)

    # Generate the AI explanation only when no saved report exists.
    explanation = generate_explanation(selected_report)

    report = {
        "request_id": request_id,
        "change_type": selected_report["change_type"],
        "description": selected_report["description"],
        "impact": selected_report["impact"],
        "explanation": explanation,
        "review_status": "pending"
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
