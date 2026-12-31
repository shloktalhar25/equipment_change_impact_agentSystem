"""MCP Server exposing deterministic ECIA impact-analysis tools.

Run via:
    python -m src.mcp_server
"""

from mcp.server.fastmcp import FastMCP

from src.engine.bom_traversal import (
    find_directly_affected_assemblies,
    find_parent_assemblies,
)
from src.engine.data_loader import load_engine_data
from src.engine.document_impact import find_affected_documents
from src.engine.impact_engine import analyze_change
from src.engine.test_impact import find_affected_tests

mcp = FastMCP("ecia-impact-server")


@mcp.tool()
def analyze_change_impact(component_id: str, change_type: str = "replace_part") -> dict:
    """Run full deterministic engineering change impact analysis for a component."""
    data = load_engine_data()
    return analyze_change(component_id=component_id, change_type=change_type, data=data)


@mcp.tool()
def get_bom(component_id: str) -> list[dict]:
    """Find assemblies directly containing the given component_id via BOM lines."""
    data = load_engine_data()
    return list(find_directly_affected_assemblies(component_id, data).values())


@mcp.tool()
def get_parents(assembly_ids: list[str]) -> list[dict]:
    """Traverse upward from assembly_ids to find all propagated parent assemblies."""
    data = load_engine_data()
    seed = {
        aid: {"assembly_id": aid, "impact_type": "direct", "evidence": []}
        for aid in assembly_ids
    }
    return list(find_parent_assemblies(seed, data).values())


@mcp.tool()
def find_tests(
    assembly_ids: list[str],
    component_class: str,
    change_type: str = "replace_part",
) -> list[dict]:
    """Find qualification tests affected by the given assemblies and component class."""
    data = load_engine_data()
    affected_assemblies = {aid: {"assembly_id": aid} for aid in assembly_ids}
    return find_affected_tests(affected_assemblies, component_class, change_type, data)


@mcp.tool()
def find_documents(
    assembly_ids: list[str],
    component_class: str,
    change_type: str = "replace_part",
) -> list[dict]:
    """Find controlled technical documents affected by the given assemblies and component class."""
    data = load_engine_data()
    affected_assemblies = {aid: {"assembly_id": aid} for aid in assembly_ids}
    return find_affected_documents(affected_assemblies, component_class, change_type, data)


if __name__ == "__main__":
    mcp.run()
