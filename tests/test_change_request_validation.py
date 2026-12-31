import pytest

from src.api.main import CustomChangeRequest, validate_custom_change_request
from src.engine.data_loader import load_engine_data


def _data():
    return load_engine_data()


def test_missing_existing_component_rejected():
    payload = CustomChangeRequest(
        change_type="replace_part",
        existing_component_id="",
        proposed_component_id="COMP-018",
        change_reason="Obsolescence",
    )
    with pytest.raises(ValueError, match="existing_component_id"):
        validate_custom_change_request(payload, _data())


def test_missing_proposed_replacement_component_rejected():
    payload = CustomChangeRequest(
        change_type="replace_part",
        existing_component_id="COMP-001",
        proposed_component_id=None,
        change_reason="Obsolescence",
    )
    with pytest.raises(ValueError, match="proposed_component_id"):
        validate_custom_change_request(payload, _data())


def test_same_component_as_replacement_rejected():
    payload = CustomChangeRequest(
        change_type="replace_part",
        existing_component_id="COMP-001",
        proposed_component_id="COMP-001",
        change_reason="Self replacement",
    )
    with pytest.raises(ValueError, match="cannot be the same"):
        validate_custom_change_request(payload, _data())


def test_missing_supplier_information_rejected():
    payload = CustomChangeRequest(
        change_type="new_supplier_same_spec",
        existing_component_id="COMP-001",
        existing_supplier="Supplier-A",
        proposed_supplier="",
        spec_unchanged_confirmed=True,
        change_reason="Dual sourcing",
    )
    with pytest.raises(ValueError, match="proposed_supplier"):
        validate_custom_change_request(payload, _data())


def test_supplier_change_without_spec_confirmation_rejected():
    payload = CustomChangeRequest(
        change_type="new_supplier_same_spec",
        existing_component_id="COMP-001",
        existing_supplier="Supplier-A",
        proposed_supplier="Supplier-Z",
        spec_unchanged_confirmed=False,
        change_reason="Dual sourcing",
    )
    with pytest.raises(ValueError, match="spec_unchanged_confirmed"):
        validate_custom_change_request(payload, _data())


def test_distinction_between_replace_part_and_supplier_change():
    data = _data()

    rep = validate_custom_change_request(
        CustomChangeRequest(
            change_type="replace_part",
            existing_component_id="COMP-001",
            proposed_component_id="COMP-018",
            change_reason="EOL replacement",
        ),
        data,
    )
    assert rep["proposed_component_id"] == "COMP-018"
    assert rep["spec_unchanged_confirmed"] is False

    sup = validate_custom_change_request(
        CustomChangeRequest(
            change_type="new_supplier_same_spec",
            existing_component_id="COMP-001",
            existing_supplier="Supplier-A",
            proposed_supplier="Supplier-Z",
            spec_unchanged_confirmed=True,
            change_reason="Second source",
        ),
        data,
    )
    assert sup["proposed_component_id"] is None
    assert sup["proposed_supplier"] == "Supplier-Z"
    assert sup["spec_unchanged_confirmed"] is True
