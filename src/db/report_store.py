
import os
import json
from pathlib import Path

from src.db.supabase_client import supabase


USE_SUPABASE = (
    os.getenv("USE_SUPABASE", "false").lower() == "true"
)


def get_report(request_id: str, local_path: Path):
    """Retrieve a report from Supabase or local JSON."""

    if USE_SUPABASE:
        response = (
            supabase
            .table("impact_reports")
            .select("report")
            .eq("request_id", request_id)
            .execute()
        )

        if response.data:
            return response.data[0]["report"]

        return None

    if local_path.exists():
        with open(local_path, "r", encoding="utf-8") as file:
            return json.load(file)

    return None


def save_report(report: dict, local_path: Path):
    """Save a report to Supabase or local JSON."""

    request_id = report["request_id"]

    if USE_SUPABASE:
        (
            supabase
            .table("impact_reports")
            .upsert({
                "request_id": request_id,
                "report": report
            })
            .execute()
        )
        return

    local_path.parent.mkdir(parents=True, exist_ok=True)

    with open(local_path, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )
