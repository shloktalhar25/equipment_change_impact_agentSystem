def find_affected_products(affected_assemblies, data):
    """
    Identify products containing affected assemblies.
    """

    affected_products = {}

    for assembly_id in affected_assemblies:

        assembly = data["assembly_lookup"][assembly_id]
        product_id = assembly["product_id"]

        if product_id not in affected_products:
            product = data["product_lookup"][product_id]

            affected_products[product_id] = {
                "product_id": product_id,
                "product_name": product["name"],
                "affected_assemblies": []
            }

        affected_products[product_id]["affected_assemblies"].append(
            assembly_id
        )

    return affected_products