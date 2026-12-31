import json
from types import SimpleNamespace

from src.agent.free_acting_agent import execute_tool, run_free_acting_agent
from src.engine.data_loader import load_engine_data


def test_execute_tool_chain_cr001():
    data = load_engine_data()
    bom = execute_tool("get_bom", {"component_id": "COMP-001"}, data)
    assert len(bom["direct_assemblies"]) == 6

    parents = execute_tool("get_parents", {"assembly_ids": bom["direct_assemblies"]}, data)
    assert len(parents["all_assemblies"]) == 12
    assert len(parents["affected_products"]) == 3

    tests = execute_tool(
        "find_tests",
        {"assembly_ids": parents["all_assemblies"], "component_class": "capacitor", "change_type": "replace_part"},
        data,
    )
    assert len(tests["affected_tests"]) == 19

    docs = execute_tool(
        "find_documents",
        {"assembly_ids": parents["all_assemblies"], "component_class": "capacitor", "change_type": "replace_part"},
        data,
    )
    assert len(docs["affected_documents"]) == 18


def test_run_free_acting_agent_with_mock_client():
    data = load_engine_data()

    step_responses = [
        SimpleNamespace(
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5, total_tokens=15),
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content="",
                        tool_calls=[
                            SimpleNamespace(
                                id="call_1",
                                function=SimpleNamespace(
                                    name="get_bom",
                                    arguments=json.dumps({"component_id": "COMP-001"}),
                                ),
                            )
                        ],
                    )
                )
            ],
        ),
        SimpleNamespace(
            usage=SimpleNamespace(prompt_tokens=20, completion_tokens=10, total_tokens=30),
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(
                        content=json.dumps({
                            "affected_assemblies": ["A-003"],
                            "affected_products": ["P-001"],
                            "affected_tests": ["TEST-005"],
                            "affected_documents": ["DOC-001"],
                        }),
                        tool_calls=[],
                    )
                )
            ],
        ),
    ]

    class MockClient:
        def __init__(self):
            self.idx = 0
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

        def _create(self, **kwargs):
            resp = step_responses[self.idx]
            self.idx += 1
            return resp

    res = run_free_acting_agent("COMP-001", "replace_part", data=data, client=MockClient())
    assert res["affected_assemblies"] == ["A-003"]
    assert res["tool_trace"] == [{"tool": "get_bom", "args": {"component_id": "COMP-001"}}]
    assert res["token_usage"]["total_tokens"] == 45
