def find_affected_tests(
    affected_assemblies,
    component_class,
    change_type,
    data
):
    affected_tests = {}

    for assembly_id in affected_assemblies:

        tests = data["tests_by_assembly"].get(assembly_id, [])

        for test in tests:

            if change_type == "new_supplier_same_spec":
                if test["type"] != "incoming_inspection":
                    continue

            affected_tests[test["test_id"]] = test

    # Include component-class-linked tests for every change type.
    tests = data["tests_by_class"].get(component_class, [])

    for test in tests:

        if change_type == "new_supplier_same_spec":
            if test["type"] != "incoming_inspection":
                continue

        affected_tests[test["test_id"]] = test

    return list(affected_tests.values())