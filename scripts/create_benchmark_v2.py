import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "data" / "generated"
OUT_DIR = ROOT / "data" / "benchmark_v2"


def read_csv(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, fieldnames, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_dataset():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Copy base tables and extend with edge-case entities
    products = read_csv(SRC_DIR / "products.csv")
    products.extend([
        {"product_id": "P-004", "name": "Thermal Mass Spectrometer"},
        {"product_id": "P-005", "name": "Optical Emission Analyzer"},
    ])
    write_csv(OUT_DIR / "products.csv", ["product_id", "name"], products)

    assemblies = read_csv(SRC_DIR / "assemblies.csv")
    assemblies.extend([
        # 4-level hierarchy under P-004
        {"assembly_id": "A-021", "product_id": "P-004", "parent_assembly_id": "", "name": "TMS Main Chassis", "revision": "Rev-A"},
        {"assembly_id": "A-022", "product_id": "P-004", "parent_assembly_id": "A-021", "name": "TMS Core Module", "revision": "Rev-A"},
        {"assembly_id": "A-023", "product_id": "P-004", "parent_assembly_id": "A-022", "name": "TMS Sensor Sub-Module", "revision": "Rev-A"},
        {"assembly_id": "A-024", "product_id": "P-004", "parent_assembly_id": "A-023", "name": "TMS Acquisition PCB A", "revision": "Rev-A"},
        {"assembly_id": "A-025", "product_id": "P-004", "parent_assembly_id": "A-023", "name": "TMS Acquisition PCB B", "revision": "Rev-A"},
        # P-005 assemblies
        {"assembly_id": "A-026", "product_id": "P-005", "parent_assembly_id": "", "name": "OEA Main Assembly", "revision": "Rev-A"},
        {"assembly_id": "A-027", "product_id": "P-005", "parent_assembly_id": "A-026", "name": "OEA Power Board", "revision": "Rev-A"},
        {"assembly_id": "A-028", "product_id": "P-005", "parent_assembly_id": "A-026", "name": "OEA Control Board", "revision": "Rev-A"},
        # Broken / cyclic assemblies for negative & edge testing
        {"assembly_id": "A-029", "product_id": "P-005", "parent_assembly_id": "A-999", "name": "OEA Dangling Parent Board", "revision": "Rev-A"},
        {"assembly_id": "A-030", "product_id": "P-999", "parent_assembly_id": "", "name": "Orphan Product Assembly", "revision": "Rev-A"},
        {"assembly_id": "A-031", "product_id": "P-005", "parent_assembly_id": "A-032", "name": "Cyclic Assembly 1", "revision": "Rev-A"},
        {"assembly_id": "A-032", "product_id": "P-005", "parent_assembly_id": "A-031", "name": "Cyclic Assembly 2", "revision": "Rev-A"},
    ])
    write_csv(OUT_DIR / "assemblies.csv", ["assembly_id", "product_id", "parent_assembly_id", "name", "revision"], assemblies)

    components = read_csv(SRC_DIR / "components.csv")
    components.extend([
        {"component_id": "COMP-151", "part_number": "RLY-9001", "class": "relay", "supplier": "Supplier-B", "lifecycle_status": "active"},
        {"component_id": "COMP-152", "part_number": "C-9002", "class": "capacitor", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-153", "part_number": "R-9003", "class": "resistor", "supplier": "Supplier-C", "lifecycle_status": "active"},
        {"component_id": "COMP-154", "part_number": "IC-9004", "class": "ic", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-155", "part_number": "CON-9005", "class": "connector", "supplier": "Supplier-B", "lifecycle_status": "active"},
        {"component_id": "COMP-156", "part_number": "C-9006", "class": "capacitor", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-157", "part_number": "R-9007", "class": "resistor", "supplier": "Supplier-B", "lifecycle_status": "active"},
        {"component_id": "COMP-158", "part_number": "SNS-9008", "class": "sensor", "supplier": "Supplier-C", "lifecycle_status": "active"},
        {"component_id": "COMP-159", "part_number": "IND-9009", "class": "inductor", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-160", "part_number": "CON-9010", "class": "connector", "supplier": "Supplier-B", "lifecycle_status": "active"},
        {"component_id": "COMP-161", "part_number": "OSC-9011", "class": "oscillator", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-162", "part_number": "R-9012", "class": "resistor", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-163", "part_number": "R-9013", "class": "resistor", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-164", "part_number": "R-9014", "class": "resistor", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-165", "part_number": "R-9015", "class": "resistor", "supplier": "Supplier-A", "lifecycle_status": "active"},
        {"component_id": "COMP-166", "part_number": "R-9016", "class": "resistor", "supplier": "Supplier-D", "lifecycle_status": "obsolete"},
    ])
    write_csv(OUT_DIR / "components.csv", ["component_id", "part_number", "class", "supplier", "lifecycle_status"], components)

    bom_lines = read_csv(SRC_DIR / "bom_lines.csv")
    bom_lines.extend([
        # COMP-151 & COMP-152: intentionally unused (0 BOM lines)
        # COMP-153: duplicate BOM ref in A-024
        {"bom_line_id": "BOM-0159", "assembly_id": "A-024", "component_id": "COMP-153", "ref_designator": "R10", "qty": "1"},
        {"bom_line_id": "BOM-0160", "assembly_id": "A-024", "component_id": "COMP-153", "ref_designator": "R11", "qty": "2"},
        # COMP-154: multi-child parent (A-024 and A-025 -> A-023)
        {"bom_line_id": "BOM-0161", "assembly_id": "A-024", "component_id": "COMP-154", "ref_designator": "U1", "qty": "1"},
        {"bom_line_id": "BOM-0162", "assembly_id": "A-025", "component_id": "COMP-154", "ref_designator": "U2", "qty": "1"},
        # COMP-155: mixed direct (A-022) + child (A-023)
        {"bom_line_id": "BOM-0163", "assembly_id": "A-022", "component_id": "COMP-155", "ref_designator": "J1", "qty": "1"},
        {"bom_line_id": "BOM-0164", "assembly_id": "A-023", "component_id": "COMP-155", "ref_designator": "J2", "qty": "1"},
        # COMP-156: shared across 3 products (P-001, P-004, P-005)
        {"bom_line_id": "BOM-0165", "assembly_id": "A-003", "component_id": "COMP-156", "ref_designator": "C99", "qty": "2"},
        {"bom_line_id": "BOM-0166", "assembly_id": "A-024", "component_id": "COMP-156", "ref_designator": "C98", "qty": "2"},
        {"bom_line_id": "BOM-0167", "assembly_id": "A-026", "component_id": "COMP-156", "ref_designator": "C97", "qty": "1"},
        # COMP-157: 4-level leaf A-025
        {"bom_line_id": "BOM-0168", "assembly_id": "A-025", "component_id": "COMP-157", "ref_designator": "R50", "qty": "4"},
        # COMP-158: A-026 (sensor)
        {"bom_line_id": "BOM-0169", "assembly_id": "A-026", "component_id": "COMP-158", "ref_designator": "S1", "qty": "1"},
        # COMP-159: A-027 (inductor)
        {"bom_line_id": "BOM-0170", "assembly_id": "A-027", "component_id": "COMP-159", "ref_designator": "L1", "qty": "1"},
        # COMP-160: A-027 (connector)
        {"bom_line_id": "BOM-0171", "assembly_id": "A-027", "component_id": "COMP-160", "ref_designator": "J9", "qty": "1"},
        # COMP-161: A-028 (oscillator)
        {"bom_line_id": "BOM-0172", "assembly_id": "A-028", "component_id": "COMP-161", "ref_designator": "Y1", "qty": "1"},
        # COMP-162: A-029 (dangling parent A-999)
        {"bom_line_id": "BOM-0173", "assembly_id": "A-029", "component_id": "COMP-162", "ref_designator": "R80", "qty": "1"},
        # COMP-163: A-030 (dangling product P-999)
        {"bom_line_id": "BOM-0174", "assembly_id": "A-030", "component_id": "COMP-163", "ref_designator": "R81", "qty": "1"},
        # COMP-164: dangling assembly A-998 in BOM
        {"bom_line_id": "BOM-0175", "assembly_id": "A-998", "component_id": "COMP-164", "ref_designator": "R82", "qty": "1"},
        # COMP-165: cyclic A-031 <-> A-032
        {"bom_line_id": "BOM-0176", "assembly_id": "A-031", "component_id": "COMP-165", "ref_designator": "R83", "qty": "1"},
        # COMP-166: obsolete component on A-026 and A-028
        {"bom_line_id": "BOM-0177", "assembly_id": "A-026", "component_id": "COMP-166", "ref_designator": "R84", "qty": "1"},
        {"bom_line_id": "BOM-0178", "assembly_id": "A-028", "component_id": "COMP-166", "ref_designator": "R85", "qty": "2"},
    ])
    write_csv(OUT_DIR / "bom_lines.csv", ["bom_line_id", "assembly_id", "component_id", "ref_designator", "qty"], bom_lines)

    tests = read_csv(SRC_DIR / "tests.csv")
    tests.extend([
        {"test_id": "TEST-041", "name": "TMS Vibration Test", "type": "environmental", "applies_to_assembly_id": "A-021", "applies_to_component_class": ""},
        {"test_id": "TEST-042", "name": "TMS Acquisition Functional Test", "type": "functional", "applies_to_assembly_id": "A-024", "applies_to_component_class": ""},
        {"test_id": "TEST-043", "name": "Sensor Incoming Inspection", "type": "incoming_inspection", "applies_to_assembly_id": "", "applies_to_component_class": "sensor"},
        {"test_id": "TEST-044", "name": "OEA Main Electrical Test", "type": "electrical", "applies_to_assembly_id": "A-026", "applies_to_component_class": ""},
        {"test_id": "TEST-045", "name": "OEA Power Incoming Inspection", "type": "incoming_inspection", "applies_to_assembly_id": "A-026", "applies_to_component_class": ""},
        {"test_id": "TEST-046", "name": "Orphaned Assembly Test", "type": "functional", "applies_to_assembly_id": "A-999", "applies_to_component_class": ""},
        {"test_id": "TEST-047", "name": "OEA Control Calibration", "type": "calibration", "applies_to_assembly_id": "A-028", "applies_to_component_class": ""},
    ])
    write_csv(OUT_DIR / "tests.csv", ["test_id", "name", "type", "applies_to_assembly_id", "applies_to_component_class"], tests)

    documents = read_csv(SRC_DIR / "documents.csv")
    documents.extend([
        {"doc_id": "DOC-041", "title": "TMS Main Assembly Drawing", "type": "drawing", "linked_assembly_id": "A-021", "linked_component_class": ""},
        {"doc_id": "DOC-042", "title": "TMS PCB A Instruction", "type": "assembly_instruction", "linked_assembly_id": "A-024", "linked_component_class": ""},
        {"doc_id": "DOC-043", "title": "Sensor Supplier Qualification", "type": "supplier_qualification", "linked_assembly_id": "", "linked_component_class": "sensor"},
        {"doc_id": "DOC-044", "title": "OEA Main Drawing", "type": "drawing", "linked_assembly_id": "A-026", "linked_component_class": ""},
        {"doc_id": "DOC-045", "title": "Connector Supplier Qualification", "type": "supplier_qualification", "linked_assembly_id": "", "linked_component_class": "connector"},
        {"doc_id": "DOC-046", "title": "OEA Power Instruction", "type": "assembly_instruction", "linked_assembly_id": "A-027", "linked_component_class": ""},
        {"doc_id": "DOC-047", "title": "Orphaned Assembly Manual", "type": "service_manual", "linked_assembly_id": "A-999", "linked_component_class": ""},
        {"doc_id": "DOC-048", "title": "OEA Control Test Procedure", "type": "test_procedure", "linked_assembly_id": "A-028", "linked_component_class": ""},
    ])
    write_csv(OUT_DIR / "documents.csv", ["doc_id", "title", "type", "linked_assembly_id", "linked_component_class"], documents)

    new_crs = [
        {"request_id": "CR-101", "change_type": "remove_part", "component_id": "COMP-151", "part_number": "RLY-9001", "replacement_component_id": "", "replacement_part_number": "", "new_supplier": "", "description": "Remove unused relay RLY-9001."},
        {"request_id": "CR-102", "change_type": "remove_part", "component_id": "COMP-152", "part_number": "C-9002", "replacement_component_id": "", "replacement_part_number": "", "new_supplier": "", "description": "Remove unused capacitor C-9002."},
        {"request_id": "CR-103", "change_type": "replace_part", "component_id": "COMP-153", "part_number": "R-9003", "replacement_component_id": "COMP-157", "replacement_part_number": "R-9007", "new_supplier": "", "description": "Replace R-9003 with R-9007 (duplicate BOM refs on A-024)."},
        {"request_id": "CR-104", "change_type": "replace_part", "component_id": "COMP-154", "part_number": "IC-9004", "replacement_component_id": "COMP-018", "replacement_part_number": "C-0018", "new_supplier": "", "description": "Replace IC-9004 across sibling PCBs A-024 and A-025."},
        {"request_id": "CR-105", "change_type": "replace_part", "component_id": "COMP-155", "part_number": "CON-9005", "replacement_component_id": "COMP-160", "replacement_part_number": "CON-9010", "new_supplier": "", "description": "Replace CON-9005 used in both parent A-022 and child A-023."},
        {"request_id": "CR-106", "change_type": "replace_part", "component_id": "COMP-156", "part_number": "C-9006", "replacement_component_id": "COMP-018", "replacement_part_number": "C-0018", "new_supplier": "", "description": "Replace shared capacitor C-9006 across 3 products."},
        {"request_id": "CR-107", "change_type": "remove_part", "component_id": "COMP-157", "part_number": "R-9007", "replacement_component_id": "", "replacement_part_number": "", "new_supplier": "", "description": "Remove R-9007 from 4-level leaf A-025."},
        {"request_id": "CR-108", "change_type": "new_supplier_same_spec", "component_id": "COMP-158", "part_number": "SNS-9008", "replacement_component_id": "", "replacement_part_number": "", "new_supplier": "Supplier-X", "description": "New supplier for sensor SNS-9008 with qualification doc and incoming test."},
        {"request_id": "CR-109", "change_type": "new_supplier_same_spec", "component_id": "COMP-159", "part_number": "IND-9009", "replacement_component_id": "", "replacement_part_number": "", "new_supplier": "Supplier-X", "description": "New supplier for inductor IND-9009 with no qualification docs."},
        {"request_id": "CR-110", "change_type": "new_supplier_same_spec", "component_id": "COMP-160", "part_number": "CON-9010", "replacement_component_id": "", "replacement_part_number": "", "new_supplier": "Supplier-Y", "description": "New supplier for connector CON-9010 with class-level qualification doc."},
        {"request_id": "CR-111", "change_type": "replace_part", "component_id": "COMP-161", "part_number": "OSC-9011", "replacement_component_id": "COMP-018", "replacement_part_number": "C-0018", "new_supplier": "", "description": "Replace OSC-9011 on A-028 while orphaned test/doc point to A-999."},
        {"request_id": "CR-112", "change_type": "replace_part", "component_id": "COMP-162", "part_number": "R-9012", "replacement_component_id": "COMP-157", "replacement_part_number": "R-9007", "new_supplier": "", "description": "Replace R-9012 on A-029 which has dangling parent_assembly_id A-999."},
        {"request_id": "CR-113", "change_type": "replace_part", "component_id": "COMP-163", "part_number": "R-9013", "replacement_component_id": "COMP-157", "replacement_part_number": "R-9007", "new_supplier": "", "description": "Replace R-9013 on A-030 which has dangling product_id P-999."},
        {"request_id": "CR-114", "change_type": "replace_part", "component_id": "COMP-164", "part_number": "R-9014", "replacement_component_id": "COMP-157", "replacement_part_number": "R-9007", "new_supplier": "", "description": "Replace R-9014 whose BOM line points to missing assembly A-998."},
        {"request_id": "CR-115", "change_type": "replace_part", "component_id": "COMP-165", "part_number": "R-9015", "replacement_component_id": "COMP-157", "replacement_part_number": "R-9007", "new_supplier": "", "description": "Replace R-9015 on cyclic assembly A-031 <-> A-032."},
        {"request_id": "CR-116", "change_type": "replace_part", "component_id": "COMP-999", "part_number": "UNK-9999", "replacement_component_id": "COMP-157", "replacement_part_number": "R-9007", "new_supplier": "", "description": "Invalid unknown component COMP-999."},
        {"request_id": "CR-117", "change_type": "obsolete_part", "component_id": "COMP-153", "part_number": "R-9003", "replacement_component_id": "", "replacement_part_number": "", "new_supplier": "", "description": "Unsupported change_type obsolete_part."},
        {"request_id": "CR-118", "change_type": "replace_part", "component_id": "COMP-166", "part_number": "R-9016", "replacement_component_id": "COMP-157", "replacement_part_number": "R-9007", "new_supplier": "", "description": "Replace obsolete component COMP-166 on A-026 and A-028."},
    ]
    write_csv(
        OUT_DIR / "change_requests.csv",
        ["request_id", "change_type", "component_id", "part_number", "replacement_component_id", "replacement_part_number", "new_supplier", "description"],
        new_crs,
    )
    print(f"Created benchmark_v2 dataset in {OUT_DIR} with {len(new_crs)} change requests.")


if __name__ == "__main__":
    build_dataset()
