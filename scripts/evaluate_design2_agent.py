"""Evaluate Design 2 (Free-Acting Agent) across the 15 change requests vs answer_key.json."""

import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.evaluate_impact_engine import calculate_metrics
from src.agent.free_acting_agent import run_free_acting_agent
from src.engine.data_loader import load_engine_data


def main():
    data = load_engine_data()
    with open(ROOT / "data" / "generated" / "change_requests.csv", "r", encoding="utf-8", newline="") as f:
        crs = list(csv.DictReader(f))
    ak = json.loads((ROOT / "answer_key" / "answer_key.json").read_text(encoding="utf-8"))
    ak_map = {x["request_id"]: x for x in ak}

    results = []
    for idx, cr in enumerate(crs, start=1):
        rid = cr["request_id"]
        print(f"[{idx}/{len(crs)}] Running Design 2 for {rid} ({cr['component_id']}, {cr['change_type']})...")
        try:
            out = run_free_acting_agent(cr["component_id"], cr["change_type"], data=data)
            exp = ak_map[rid]
            cats = {}
            for cname, key in [
                ("assemblies", "affected_assemblies"),
                ("products", "affected_products"),
                ("tests", "affected_tests"),
                ("documents", "affected_documents"),
            ]:
                cats[cname] = calculate_metrics(set(exp[key].keys()), set(out[key]))
            results.append({
                "request_id": rid,
                "status": "ok",
                "execution_time_seconds": out["execution_time_seconds"],
                "token_usage": out["token_usage"],
                "tool_calls_count": len(out["tool_trace"]),
                "categories": cats,
            })
        except Exception as err:
            results.append({"request_id": rid, "status": "error", "error": str(err), "categories": {}})
        if idx < len(crs):
            time.sleep(2)

    out_path = ROOT / "data" / "generated" / "design2_evaluation.json"
    out_path.write_text(json.dumps(results, indent=4), encoding="utf-8")
    print(f"Saved Design 2 evaluation to {out_path}")


if __name__ == "__main__":
    main()
