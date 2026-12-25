
from dataclasses import dataclass
from typing import Optional


@dataclass
class Product:
    product_id: str
    name: str


@dataclass
class Assembly:
    assembly_id: str
    product_id: str
    parent_assembly_id: Optional[str]
    name: str
    revision: str


@dataclass
class Component:
    component_id: str
    part_number: str
    component_class: str
    supplier: str
    lifecycle_status: str


@dataclass
class BOMLine:
    assembly_id: str
    component_id: str
    ref_designator: str
    qty: int


@dataclass
class Test:
    test_id: str
    name: str
    test_type: str
    applies_to_assembly_id: Optional[str]
    applies_to_component_class: Optional[str]


@dataclass
class Document:
    doc_id: str
    title: str
    document_type: str
    linked_assembly_id: Optional[str]
    linked_component_class: Optional[str]
