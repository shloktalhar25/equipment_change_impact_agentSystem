import sys
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.engine.data_loader import load_engine_data
from src.engine.impact_engine import analyze_change
from src.agent.explanation_agent import generate_item_explanations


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

result = generate_item_explanations(report)

print("Total explanations:", result["total_items"])

for item in result["explanations"][:5]:
    print(json.dumps(item, indent=2))