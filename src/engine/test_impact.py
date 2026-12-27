
def find_affected_tests(
    affected_assemblies,
    component_class,
    change_type,
    data
):
    """
    Identify affected tests and preserve the reason
    each test was included.
    """

    affected_tests = {}

    # Tests linked directly to affected assemblies.
    for assembly_id in affected_assemblies:

        tests = data["tests_by_assembly"].get(assembly_id, [])

        for test in tests:

            if (
                change_type == "new_supplier_same_spec"
                and test["type"] != "incoming_inspection"
            ):
                continue

            test_id = test["test_id"]

            if test_id not in affected_tests:
                affected_tests[test_id] = {
                    **test,
                    "evidence": []
                }

            evidence = {
                "source_type": "test",
                "source_id": test_id,
                "relationship": "applies_to_assembly",
                "assembly_id": assembly_id
            }

            if evidence not in affected_tests[test_id]["evidence"]:
                affected_tests[test_id]["evidence"].append(evidence)

    # Tests linked to the changed component class.
    tests = data["tests_by_class"].get(component_class, [])

    for test in tests:

        if (
            change_type == "new_supplier_same_spec"
            and test["type"] != "incoming_inspection"
        ):
            continue

        test_id = test["test_id"]

        if test_id not in affected_tests:
            affected_tests[test_id] = {
                **test,
                "evidence": []
            }

        evidence = {
            "source_type": "test",
            "source_id": test_id,
            "relationship": "applies_to_component_class",
            "component_class": component_class
        }

        if evidence not in affected_tests[test_id]["evidence"]:
            affected_tests[test_id]["evidence"].append(evidence)

    return list(affected_tests.values())
