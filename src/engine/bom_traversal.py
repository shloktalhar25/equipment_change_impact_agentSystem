
def find_directly_affected_assemblies(component_id, data, warnings=None):
    """
    Find assemblies that directly contain the changed component.

    Preserve the original BOM record as traceable evidence.
    """

    bom_lines = data["bom_by_component"].get(component_id, [])

    affected = {}

    for line in bom_lines:
        assembly_id = line["assembly_id"]

        if assembly_id not in data["assembly_lookup"]:
            if warnings is not None:
                warnings.append(
                    f"Missing assembly '{assembly_id}' referenced by BOM line '{line['bom_line_id']}'."
                )
            continue

        evidence = {
            "source_type": "bom_line",
            "source_id": line["bom_line_id"],
            "assembly_id": assembly_id,
            "component_id": component_id,
            "ref_designator": line["ref_designator"],
            "quantity": line["qty"]
        }

        if assembly_id not in affected:
            affected[assembly_id] = {
                "assembly_id": assembly_id,
                "impact_type": "direct",
                "evidence": []
            }

        affected[assembly_id]["evidence"].append(evidence)

    return affected



def find_parent_assemblies(affected_assemblies, data, warnings=None):
    """
    Traverse upward through the assembly hierarchy.

    Preserve the exact child-to-parent relationship
    responsible for each inherited impact.
    """

    all_affected = {
        assembly_id: {
            **record,
            "evidence": list(record["evidence"])
        }
        for assembly_id, record in affected_assemblies.items()
    }

    current_level = set(affected_assemblies.keys())

    # Track visited assemblies separately.
    visited = set(current_level)

    while current_level:

        next_level = set()

        for assembly_id in current_level:

            assembly = data["assembly_lookup"].get(assembly_id)

            if not assembly:
                continue

            parent_id = assembly["parent_assembly_id"]

            if not parent_id:
                continue

            if parent_id not in data["assembly_lookup"]:
                if warnings is not None:
                    warnings.append(
                        f"Missing parent assembly '{parent_id}' referenced by assembly '{assembly_id}'."
                    )
                continue

            if parent_id not in all_affected:

                all_affected[parent_id] = {
                    "assembly_id": parent_id,
                    "impact_type": "parent",
                    "evidence": []
                }

            parent_evidence = {
                "source_type": "assembly",
                "source_id": assembly_id,
                "relationship": "parent_child",
                "child_assembly_id": assembly_id,
                "parent_assembly_id": parent_id
            }

            if parent_evidence not in all_affected[parent_id]["evidence"]:
                all_affected[parent_id]["evidence"].append(
                    parent_evidence
                )

            # Continue traversal if this parent hasn't been visited.
            if parent_id not in visited:
                next_level.add(parent_id)
                visited.add(parent_id)

        current_level = next_level

    return all_affected
