def find_affected_documents(
    affected_assemblies,
    component_class,
    change_type,
    data
):
    affected_documents = {}

    for assembly_id in affected_assemblies:

        documents = data["documents_by_assembly"].get(
            assembly_id, []
        )

        for document in documents:

            if change_type == "new_supplier_same_spec":
                if document["type"] != "supplier_qualification":
                    continue

            affected_documents[document["doc_id"]] = document

    # Include component-class-linked documents for every change type.
    documents = data["documents_by_class"].get(component_class, [])

    for document in documents:

        if change_type == "new_supplier_same_spec":
            if document["type"] != "supplier_qualification":
                continue

        affected_documents[document["doc_id"]] = document

    return list(affected_documents.values())