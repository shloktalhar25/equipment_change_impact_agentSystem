import json
from pathlib import Path

from fastapi import FastAPI, HTTPException

from src.agent.explanation_agent import generate_explanation
from fastapi.middleware.cors import CORSMiddleware

BASE_DIR = Path(__file__).resolve().parents[2]

RESULTS_PATH = (
    BASE_DIR / "data" / "generated" / "impact_results.json"
)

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


@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "application": "Engineering Change Impact Analysis"
    }


@app.get("/api/reports/{request_id}")
def generate_report(request_id: str):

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

    try:
        explanation = generate_explanation(selected_report)

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Report generation failed: {str(error)}"
        )

    return {
        "request_id": request_id,
        "change_type": selected_report["change_type"],
        "description": selected_report["description"],

        # Original deterministic findings remain unchanged.
        "impact": selected_report["impact"],

        # AI-generated engineering report narrative.
        "explanation": explanation,

        "review_status": "pending"
    }