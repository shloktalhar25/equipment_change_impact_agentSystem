
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)


def _format_evidence(evidence_list):
    parts = []
    for ev in evidence_list or []:
        if isinstance(ev, dict):
            parts.append(str(ev.get("source_id") or ev.get("relationship") or ev))
        else:
            parts.append(str(ev))
    return ", ".join(parts)


def generate_pdf(report):
    buffer = BytesIO()

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#172554"),
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=12,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="SmallCell",
        parent=styles["BodyText"],
        fontSize=8,
        leading=11,
        wordWrap="CJK"
    ))

    story = []

    impact = report.get("impact", {})
    explanation = report.get("explanation", {})

    # Report heading
    story.append(Paragraph(
        "Engineering Change Impact Analysis",
        styles["ReportTitle"]
    ))

    story.append(Paragraph(
        f"Change Request: {report.get('request_id', 'N/A')}",
        styles["Heading2"]
    ))

    story.append(Paragraph(
        f"Change Type: {report.get('change_type', 'N/A')}",
        styles["Normal"]
    ))

    story.append(Paragraph(
        f"Description: {report.get('description', 'N/A')}",
        styles["Normal"]
    ))

    story.append(Spacer(1, 12))

    # Impact summary
    story.append(Paragraph("Impact Summary", styles["SectionHeading"]))

    summary_data = [
        ["Category", "Affected Count"],
        ["Assemblies", len(impact.get("affected_assemblies", []))],
        ["Products", len(impact.get("affected_products", []))],
        ["Tests", len(impact.get("affected_tests", []))],
        ["Documents", len(impact.get("affected_documents", []))]
    ]

    summary_table = Table(summary_data, colWidths=[90 * mm, 45 * mm])

    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f1f5f9"))
    ]))

    story.append(summary_table)

    # AI explanation sections
    explanation_sections = [
        ("Executive Summary", "executive_summary"),
        ("Change Overview", "change_overview"),
        ("Assembly Analysis", "assembly_analysis"),
        ("Product Analysis", "product_analysis"),
        ("Test Analysis", "test_analysis"),
        ("Document Analysis", "document_analysis")
    ]

    for heading, key in explanation_sections:
        content = explanation.get(key)

        if content:
            story.append(Paragraph(heading, styles["SectionHeading"]))
            story.append(Paragraph(str(content), styles["BodyText"]))
            story.append(Spacer(1, 6))

    # Generic table builder
    def add_data_table(title, headers, rows, widths):
        story.append(Paragraph(title, styles["SectionHeading"]))

        if not rows:
            story.append(Paragraph(
                "No affected records found.",
                styles["Normal"]
            ))
            return

        table_data = [
            [Paragraph(str(header), styles["SmallCell"])
             for header in headers]
        ]

        for row in rows:
            table_data.append([
                Paragraph(str(value), styles["SmallCell"])
                for value in row
            ])

        table = Table(
            table_data,
            colWidths=widths,
            repeatRows=1
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
                colors.white,
                colors.HexColor("#f1f5f9")
            ])
        ]))

        story.append(table)

    # Affected assemblies
    add_data_table(
        "Affected Assemblies",
        ["Assembly ID", "Impact Type", "Evidence"],
        [
            [
                item.get("assembly_id", ""),
                item.get("impact_type", ""),
                _format_evidence(item.get("evidence", []))
            ]
            for item in impact.get("affected_assemblies", [])
        ],
        [40 * mm, 40 * mm, 170 * mm]
    )

    # Affected products
    add_data_table(
        "Affected Products",
        ["Product ID", "Product Name", "Affected Assemblies"],
        [
            [
                item.get("product_id", ""),
                item.get("product_name", ""),
                ", ".join(item.get("affected_assemblies", []))
            ]
            for item in impact.get("affected_products", [])
        ],
        [40 * mm, 80 * mm, 130 * mm]
    )

    # Affected tests
    add_data_table(
        "Affected Tests",
        ["Test ID", "Test Name", "Test Type"],
        [
            [
                item.get("test_id", ""),
                item.get("name", ""),
                item.get("type", "")
            ]
            for item in impact.get("affected_tests", [])
        ],
        [40 * mm, 130 * mm, 80 * mm]
    )

    # Affected documents
    add_data_table(
        "Affected Documents",
        ["Document ID", "Document Title", "Document Type"],
        [
            [
                item.get("doc_id", ""),
                item.get("title", ""),
                item.get("type", "")
            ]
            for item in impact.get("affected_documents", [])
        ],
        [40 * mm, 130 * mm, 80 * mm]
    )

    # Limitations
    limitations = explanation.get("limitations", [])

    story.append(Paragraph("Limitations", styles["SectionHeading"]))

    if limitations:
        for limitation in limitations:
            story.append(Paragraph(
                f"- {limitation}",
                styles["BodyText"]
            ))
    else:
        story.append(Paragraph(
            "No limitations were provided.",
            styles["BodyText"]
        ))

    # Engineer review
    story.append(Paragraph("Review Status", styles["SectionHeading"]))
    story.append(Paragraph(
        "Pending engineer review. This report does not constitute "
        "engineering approval or certification of component compatibility.",
        styles["BodyText"]
    ))

    pdf.build(story)

    buffer.seek(0)
    return buffer


def generate_approvals_pdf(report):
    """Generate a PDF containing per-item approval statuses, eligible items, and audit history."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ApprovalsTitle",
        parent=styles["Heading1"],
        fontSize=16,
        spaceAfter=6,
        textColor=colors.HexColor("#1e293b"),
    )
    heading_style = ParagraphStyle(
        "ApprovalsHeading",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=12,
        spaceAfter=6,
        textColor=colors.HexColor("#0f172a"),
    )
    cell_style = ParagraphStyle(
        "ApprovalsCell",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
    )

    approvals = report.get("approvals", {})
    items = list(approvals.get("items", {}).values())
    history = approvals.get("history", [])
    eligible = [i for i in items if i.get("status") == "Approved"]

    story = [
        Paragraph(
            f"Engineering Approval & Audit Report — {report.get('request_id', '')}",
            title_style,
        ),
        Paragraph(
            f"Review Status: {report.get('review_status', 'pending')} | "
            f"Total Items: {len(items)} | "
            f"Approved (Eligible): {len(eligible)} | "
            f"Pending: {sum(1 for i in items if i.get('status') == 'Pending')} | "
            f"Rejected: {sum(1 for i in items if i.get('status') == 'Rejected')}",
            styles["Normal"],
        ),
        Spacer(1, 8),
    ]

    def add_table(title, headers, rows, col_widths):
        story.append(Paragraph(title, heading_style))
        if not rows:
            story.append(Paragraph("None.", styles["Normal"]))
            return
        data = [[Paragraph(f"<b>{h}</b>", cell_style) for h in headers]]
        for row in rows:
            data.append([Paragraph(str(c or "-"), cell_style) for c in row])
        table = Table(data, colWidths=col_widths, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(table)

    add_table(
        "Per-Item Approval Status",
        ["Item ID", "Category", "Source Evidence", "Status", "Engineer", "Comments"],
        [
            [
                i.get("record_id", ""),
                i.get("record_type", ""),
                ", ".join(i.get("source_evidence_ids", [])),
                i.get("status", "Pending"),
                i.get("engineer_name") or "-",
                i.get("comments") or "-",
            ]
            for i in items
        ],
        [35 * mm, 30 * mm, 65 * mm, 25 * mm, 40 * mm, 65 * mm],
    )

    add_table(
        "Approved Items Eligible for Change Record",
        ["Item ID", "Category", "Approved By", "Comments", "Timestamp"],
        [
            [
                i.get("record_id", ""),
                i.get("record_type", ""),
                i.get("engineer_name") or "-",
                i.get("comments") or "-",
                i.get("updated_at") or "-",
            ]
            for i in eligible
        ],
        [35 * mm, 35 * mm, 45 * mm, 80 * mm, 65 * mm],
    )

    add_table(
        "Append-Only Approval Audit History",
        ["#", "Timestamp", "Item", "Category", "Transition", "Engineer", "Comments"],
        [
            [
                h.get("history_id", ""),
                h.get("timestamp", ""),
                h.get("record_id", ""),
                h.get("record_type", ""),
                f"{h.get('previous_status')} -> {h.get('decision')}",
                h.get("engineer_name", ""),
                h.get("comments") or "-",
            ]
            for h in history
        ],
        [15 * mm, 55 * mm, 30 * mm, 30 * mm, 45 * mm, 35 * mm, 50 * mm],
    )

    doc.build(story)
    buffer.seek(0)
    return buffer
