import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]


def load_json(filepath):

    with open(filepath, "r", encoding="utf-8") as file:
        return json.load(file)


def test_engine_matches_answer_key():

    engine_results = load_json(
        BASE_DIR / "data/generated/impact_results.json"
    )

    answer_key = load_json(
        BASE_DIR / "answer_key/answer_key.json"
    )

    expected_by_request = {
        item["request_id"]: item
        for item in answer_key
    }

    assert len(engine_results) == len(answer_key)

    for result in engine_results:

        request_id = result["request_id"]

        assert request_id in expected_by_request

        expected = expected_by_request[request_id]
        actual = result["impact"]

        comparisons = [
            ("affected_assemblies", "assembly_id"),
            ("affected_products", "product_id"),
            ("affected_tests", "test_id"),
            ("affected_documents", "doc_id")
        ]

        for field, id_field in comparisons:

            actual_ids = {
                item[id_field]
                for item in actual[field]
            }

            expected_ids = set(expected[field].keys())

            assert actual_ids == expected_ids, (
                f"{request_id}: mismatch in {field}\n"
                f"Missing: {expected_ids - actual_ids}\n"
                f"Unexpected: {actual_ids - expected_ids}"
            )