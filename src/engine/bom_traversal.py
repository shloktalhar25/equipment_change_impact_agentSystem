def find_directly_affected_assemblies(component_id, data):
    """
    Find assemblies that directly contain the changed component.
    """

    bom_lines = data["bom_by_component"].get(component_id, [])

    affected = {}

    for line in bom_lines:
        assembly_id = line["assembly_id"]

        affected[assembly_id] = {
            "assembly_id": assembly_id,
            "impact_type": "direct",
            "evidence": [
                f'BOM:{assembly_id}:{component_id}:{line["ref_designator"]}'
            ]
        }

    return affected


def find_parent_assemblies(affected_assemblies, data):
    """
    Traverse upward through the assembly hierarchy.
    """

    all_affected = dict(affected_assemblies)

    current_level = set(affected_assemblies.keys())

    while current_level:

        next_level = set()

        for assembly_id in current_level:

            assembly = data["assembly_lookup"][assembly_id]

            parent_id = assembly["parent_assembly_id"]

            if not parent_id:
                continue

            if parent_id not in all_affected:

                all_affected[parent_id] = {
                    "assembly_id": parent_id,
                    "impact_type": "parent",
                    "evidence": []
                }

            all_affected[parent_id]["evidence"].append(
                f"ASSEMBLY:{assembly_id}"
            )

            next_level.add(parent_id)

        current_level = next_level - set(
            affected_assemblies.keys()
        )

    return all_affected