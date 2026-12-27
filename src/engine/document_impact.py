def find_affected_documents(
    affected_assemblies,
    component_class,
    change_type,
    data
):
    affected_documents = {}

    # Documents linked directly to affected assemblies.
    for assembly_id in affected_assemblies:
        documents = data["documents_by_assembly"].get(
            assembly_id, []
        )

        for document in documents:
            if (
                change_type == "new_supplier_same_spec"
                and document["type"] != "supplier_qualification"
            ):
                continue

            doc_id = document["doc_id"]

            if doc_id not in affected_documents:
                affected_documents[doc_id] = {
                    **document,
                    "evidence": []
                }

            evidence = {
                "source_type": "document",
                "source_id": doc_id,
                "relationship": "linked_to_assembly",
                "assembly_id": assembly_id
            }

            if evidence not in affected_documents[doc_id]["evidence"]:
                affected_documents[doc_id]["evidence"].append(evidence)

    # Documents linked to the changed component class.
    documents = data["documents_by_class"].get(
        component_class, []
    )

    for document in documents:
        if (
            change_type == "new_supplier_same_spec"
            and document["type"] != "supplier_qualification"
        ):
            continue

        doc_id = document["doc_id"]

        if doc_id not in affected_documents:
            affected_documents[doc_id] = {
                **document,
                "evidence": []
            }

        evidence = {
            "source_type": "document",
            "source_id": doc_id,
            "relationship": "linked_to_component_class",
            "component_class": component_class
        }

        if evidence not in affected_documents[doc_id]["evidence"]:
            affected_documents[doc_id]["evidence"].append(evidence)

    return list(affected_documents.values())