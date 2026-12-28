
def find_affected_products(affected_assemblies, data, warnings=None):
    """
    Identify products containing affected assemblies.

    Preserve the assembly records responsible for each
    product's impact.
    """

    affected_products = {}

    for assembly_id in affected_assemblies:

        assembly = data["assembly_lookup"].get(assembly_id)
        if not assembly:
            if warnings is not None:
                warnings.append(
                    f"Missing assembly '{assembly_id}' during product lineage lookup."
                )
            continue

        product_id = assembly["product_id"]
        product = data["product_lookup"].get(product_id)
        if not product:
            if warnings is not None:
                warnings.append(
                    f"Missing product '{product_id}' referenced by assembly '{assembly_id}'."
                )
            continue

        if product_id not in affected_products:
            affected_products[product_id] = {
                "product_id": product_id,
                "product_name": product["name"],
                "affected_assemblies": [],
                "evidence": []
            }

        affected_products[product_id]["affected_assemblies"].append(
            assembly_id
        )

        evidence = {
            "source_type": "assembly",
            "source_id": assembly_id,
            "relationship": "belongs_to_product",
            "product_id": product_id
        }

        if evidence not in affected_products[product_id]["evidence"]:
            affected_products[product_id]["evidence"].append(evidence)

    return affected_products


def build_lineage_graph(
    component_id,
    affected_assemblies,
    affected_products,
    data
):
    """
    Build a source-backed lineage graph.

    Nodes:
        Component, assemblies, products.

    Edges:
        Component -> Assembly
        Child Assembly -> Parent Assembly
        Assembly -> Product
    """

    nodes = {}
    edges = {}

    def add_node(node_id, node_type, label, **attributes):
        if node_id not in nodes:
            nodes[node_id] = {
                "id": node_id,
                "type": node_type,
                "label": label,
                **attributes
            }

    def add_edge(edge_id, source, target, relationship, evidence):
        if edge_id not in edges:
            edges[edge_id] = {
                "id": edge_id,
                "source": source,
                "target": target,
                "relationship": relationship,
                "evidence": evidence
            }

    # 1. Changed component node
    component = data["component_lookup"][component_id]

    add_node(
        component_id,
        "component",
        component["part_number"],
        component_class=component["class"],
        supplier=component["supplier"]
    )

    # 2. Assembly nodes and their relationships
    for assembly_id, record in affected_assemblies.items():

        assembly = data["assembly_lookup"].get(assembly_id)
        if not assembly:
            continue

        add_node(
            assembly_id,
            "assembly",
            assembly.get("name", assembly_id),
            impact_type=record["impact_type"]
        )

        for evidence in record.get("evidence", []):

            # Direct component-to-assembly relationship
            if evidence["source_type"] == "bom_line":

                bom_id = evidence["source_id"]

                add_edge(
                    edge_id=f"bom:{bom_id}",
                    source=component_id,
                    target=assembly_id,
                    relationship="component_to_assembly",
                    evidence=evidence
                )

            # Child-to-parent assembly relationship
            elif evidence["source_type"] == "assembly":

                child_id = evidence["child_assembly_id"]
                parent_id = evidence["parent_assembly_id"]

                add_edge(
                    edge_id=f"parent:{child_id}:{parent_id}",
                    source=child_id,
                    target=parent_id,
                    relationship="child_to_parent",
                    evidence=evidence
                )

    # 3. Product nodes and assembly-to-product relationships
    for product_id, record in affected_products.items():

        add_node(
            product_id,
            "product",
            record["product_name"]
        )

        for evidence in record.get("evidence", []):

            assembly_id = evidence["source_id"]

            add_edge(
                edge_id=f"product:{assembly_id}:{product_id}",
                source=assembly_id,
                target=product_id,
                relationship="assembly_to_product",
                evidence=evidence
            )

    return {
        "nodes": list(nodes.values()),
        "edges": list(edges.values())
    }