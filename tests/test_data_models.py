
from scripts.data_models import (
    Product,
    Assembly,
    Component,
    BOMLine
)


def test_create_product():
    product = Product("P-001", "Spectrometer")
    assert product.product_id == "P-001"


def test_create_component():
    component = Component(
        "C-001",
        "C-1001",
        "capacitor",
        "Supplier-A",
        "active"
    )

    assert component.component_class == "capacitor"


def test_create_assembly():
    assembly = Assembly(
        "A-001",
        "P-001",
        None,
        "Power Module",
        "Rev-A"
    )

    assert assembly.parent_assembly_id is None


def test_create_bom_line():
    line = BOMLine("A-001", "C-001", "C12", 1)

    assert line.ref_designator == "C12"
