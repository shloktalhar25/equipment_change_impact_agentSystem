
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
                ", ".join(item.get("evidence", []))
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
