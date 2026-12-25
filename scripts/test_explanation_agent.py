import json
import sys
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv(override=True)

api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL")

api_key = os.getenv("GROQ_API_KEY")

print("API key loaded:", bool(api_key))
print("API key prefix:", api_key[:7] if api_key else "Missing")
print("Model:", model)


BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.agent.explanation_agent import generate_explanation


def main():

    report_path = (
        BASE_DIR
        / "data"
        / "generated"
        / "impact_results.json"
    )

    with open(report_path, "r", encoding="utf-8") as file:
        results = json.load(file)

    # Start with the shared capacitor replacement request
    selected_report = results[0]

    explanation = generate_explanation(selected_report)

    print("\nENGINEERING CHANGE EXPLANATION\n")

    print(json.dumps(
        explanation,
        indent=4,
        ensure_ascii=False
    ))

    output_path = (
        BASE_DIR
        / "data"
        / "generated"
        / "CR-001_explanation.json"
    )

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(explanation, file, indent=4)

    print(f"\nSaved explanation to: {output_path}")


if __name__ == "__main__":
    main()