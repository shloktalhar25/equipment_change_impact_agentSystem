import sys
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.engine.data_loader import load_engine_data
from src.engine.impact_engine import analyze_change
from src.engine.lineage import build_lineage_graph

data = load_engine_data()

impact = analyze_change(
    component_id="COMP-001",
    change_type="replace_part",
    data=data
)

graph = build_lineage_graph(
    component_id="COMP-001",
    affected_assemblies={
        item["assembly_id"]: item
        for item in impact["affected_assemblies"]
    },
    affected_products={
        item["product_id"]: item
        for item in impact["affected_products"]
    },
    data=data
)

print("Nodes:", len(graph["nodes"]))
print("Edges:", len(graph["edges"]))

print("\nFirst 5 nodes:")
print(json.dumps(graph["nodes"][:5], indent=2))

print("\nFirst 5 edges:")
print(json.dumps(graph["edges"][:5], indent=2))

output_path = BASE_DIR / "data" / "generated" / "lineage_graph.json"

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(graph, file, indent=4)

print(f"\nGraph saved to: {output_path}")