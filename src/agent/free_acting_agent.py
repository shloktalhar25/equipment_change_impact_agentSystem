"""Design 2: Free-acting LLM agent with tool-calling over deterministic ECIA tools."""

import json
import time

from src.agent.explanation_agent import MODEL, extract_token_usage, get_groq_client
from src.engine.bom_traversal import (
    find_directly_affected_assemblies,
    find_parent_assemblies,
)
from src.engine.data_loader import load_engine_data
from src.engine.document_impact import find_affected_documents
from src.engine.lineage import find_affected_products
from src.engine.test_impact import find_affected_tests

FREE_AGENT_SYSTEM_PROMPT = """
You are an Engineering Change Impact Analysis agent.
You have access to four tools:
- get_bom(component_id): returns directly affected assemblies.
- get_parents(assembly_ids): returns all assemblies (direct + propagated parents) and affected products.
- find_tests(assembly_ids, component_class, change_type): returns affected tests.
- find_documents(assembly_ids, component_class, change_type): returns affected documents.

Decide which tools to call and in what order to determine the complete impact.
When you have gathered all required impacts, return ONLY valid JSON with this exact schema:
{
  "affected_assemblies": ["A-001"],
  "affected_products": ["P-001"],
  "affected_tests": ["TEST-001"],
  "affected_documents": ["DOC-001"]
}
"""

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_bom",
            "description": "Find assemblies directly containing component_id.",
            "parameters": {
                "type": "object",
                "properties": {"component_id": {"type": "string"}},
                "required": ["component_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_parents",
            "description": "Traverse upward from assembly_ids to find all parent assemblies and affected products.",
            "parameters": {
                "type": "object",
                "properties": {
                    "assembly_ids": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["assembly_ids"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_tests",
            "description": "Find affected qualification tests for assembly_ids, component_class, and change_type.",
            "parameters": {
                "type": "object",
                "properties": {
                    "assembly_ids": {"type": "array", "items": {"type": "string"}},
                    "component_class": {"type": "string"},
                    "change_type": {"type": "string"},
                },
                "required": ["assembly_ids", "component_class", "change_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_documents",
            "description": "Find affected technical documents for assembly_ids, component_class, and change_type.",
            "parameters": {
                "type": "object",
                "properties": {
                    "assembly_ids": {"type": "array", "items": {"type": "string"}},
                    "component_class": {"type": "string"},
                    "change_type": {"type": "string"},
                },
                "required": ["assembly_ids", "component_class", "change_type"],
            },
        },
    },
]


def execute_tool(name: str, arguments: dict, data: dict) -> dict:
    if name == "get_bom":
        direct = find_directly_affected_assemblies(arguments["component_id"], data)
        return {"direct_assemblies": list(direct.keys())}

    if name == "get_parents":
        seed = {
            aid: {"assembly_id": aid, "impact_type": "direct", "evidence": []}
            for aid in arguments.get("assembly_ids", [])
        }
        all_asms = find_parent_assemblies(seed, data)
        prods = find_affected_products(all_asms, data)
        return {
            "all_assemblies": list(all_asms.keys()),
            "affected_products": list(prods.keys()),
        }

    if name == "find_tests":
        asms = {aid: {"assembly_id": aid} for aid in arguments.get("assembly_ids", [])}
        tests = find_affected_tests(
            asms, arguments["component_class"], arguments["change_type"], data
        )
        return {"affected_tests": [t["test_id"] for t in tests]}

    if name == "find_documents":
        asms = {aid: {"assembly_id": aid} for aid in arguments.get("assembly_ids", [])}
        docs = find_affected_documents(
            asms, arguments["component_class"], arguments["change_type"], data
        )
        return {"affected_documents": [d["doc_id"] for d in docs]}

    raise ValueError(f"Unknown tool: {name}")


def run_free_acting_agent(
    component_id: str,
    change_type: str,
    data: dict | None = None,
    client=None,
    max_steps: int = 8,
) -> dict:
    """Run Design 2 free-acting tool-calling agent for a single change request."""
    if data is None:
        data = load_engine_data()
    if client is None:
        client = get_groq_client()

    comp = data["component_lookup"][component_id]
    messages = [
        {"role": "system", "content": FREE_AGENT_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Analyze change_type='{change_type}' for component_id='{component_id}' "
                f"(part_number='{comp['part_number']}', class='{comp['class']}')."
            ),
        },
    ]

    token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    tool_trace = []
    start = time.perf_counter()

    for _ in range(max_steps):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
            max_completion_tokens=1500,
        )
        usage = extract_token_usage(response)
        for k in token_usage:
            token_usage[k] += usage[k]

        msg = response.choices[0].message
        tool_calls = getattr(msg, "tool_calls", None) or []

        if not tool_calls:
            elapsed = time.perf_counter() - start
            parsed = json.loads(msg.content)
            return {
                "affected_assemblies": parsed.get("affected_assemblies", []),
                "affected_products": parsed.get("affected_products", []),
                "affected_tests": parsed.get("affected_tests", []),
                "affected_documents": parsed.get("affected_documents", []),
                "tool_trace": tool_trace,
                "token_usage": token_usage,
                "execution_time_seconds": elapsed,
            }

        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in tool_calls
            ],
        })

        for tc in tool_calls:
            args = json.loads(tc.function.arguments)
            result = execute_tool(tc.function.name, args, data)
            tool_trace.append({"tool": tc.function.name, "args": args})
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result),
            })

    raise RuntimeError(f"Free-acting agent exceeded max_steps={max_steps}")
