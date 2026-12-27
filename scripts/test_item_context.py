import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.engine.data_loader import load_engine_data
from src.engine.impact_engine import analyze_change
from src.agent.explanation_agent import prepare_item_explanation_context

data = load_engine_data()

impact = analyze_change(
    component_id="COMP-001",
    change_type="replace_part",
    data=data
)

report = {
    "request_id": "CR-001",
    "change_type": "replace_part",
    "description": "Replace component",
    "changed_component": impact["changed_component"],
    "impact": impact
}

context = prepare_item_explanation_context(report)

print("Total items:", len(context["affected_items"]))

print(json.dumps(
    context["affected_items"][0],
    indent=2
))