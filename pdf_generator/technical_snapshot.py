from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from datetime import datetime


def generate_technical_snapshot_pdf(data: dict, pdf_path: str):
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        leftMargin=1 * cm,
        rightMargin=1 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    elements = []

    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CustomTitle", parent=styles["Title"],
        fontSize=18, textColor=colors.HexColor("#2F5597"),
        spaceAfter=0.3 * cm
    )
    subtitle_style = ParagraphStyle(
        "Subtitle", parent=styles["Normal"],
        fontSize=10, textColor=colors.gray, alignment=TA_CENTER
    )
    heading_style = ParagraphStyle(
        "CustomHeading", parent=styles["Heading2"],
        fontSize=14, textColor=colors.HexColor("#2F5597"),
        spaceAfter=0.2 * cm
    )
    insight_style = ParagraphStyle(
        "Insight", parent=styles["BodyText"],
        fontSize=11, leftIndent=0.3 * cm, firstLineIndent=-0.3 * cm,
    )
    date_style = ParagraphStyle(
        "DateStyle", parent=styles["Normal"],
        fontSize=10, textColor=colors.gray, alignment=TA_LEFT
    )

    # Title
    elements.append(Paragraph("Technical Market Snapshot", title_style))

    # Date
    date_para = Paragraph(
        f"Generated on: {data.get('date', datetime.now().strftime('%B %d, %Y'))}",
        date_style
    )
    elements.append(date_para)
    elements.append(Spacer(1, 0.5 * cm))

    # Insights
    insights = data.get("insights", [])
    if insights:
        elements.append(Paragraph("Insights", heading_style))
        for point in insights:
            elements.append(Paragraph(f"• {point}", insight_style))
            elements.append(Spacer(1, 0.2 * cm))
        elements.append(Spacer(1, 0.5 * cm))

    # Combine all categories into one table with category column and row spans
    snapshot = data.get("snapshot", {})
    table_data = [[
        "Category", "Index", "Close", "Support", "RSI",
        "MACD", "ATR", "OBV"
    ]]
    span_commands = []
    row_index = 1  # start after header row

    for category, indices in snapshot.items():
        category_start_row = row_index
        for index_name, values in indices.items():
            table_data.append([
                category,
                index_name,
                values.get("close", "N/A"),
                values.get("support", "N/A"),
                values.get("rsi", "N/A"),
                values.get("macd", {}).get("signal", "N/A"),
                values.get("atr", "N/A"),
                values.get("obv", "N/A"),
            ])
            row_index += 1
        category_end_row = row_index - 1
        # Apply span if more than one row in the category
        if category_end_row > category_start_row:
            span_commands.append(('SPAN', (0, category_start_row), (0, category_end_row)))
            span_commands.append(('VALIGN', (0, category_start_row), (0, category_end_row), 'MIDDLE'))
        else:
            # For single-row categories, still ensure vertical alignment
            span_commands.append(('VALIGN', (0, category_start_row), (0, category_end_row), 'MIDDLE'))

    # Build the table
    table = Table(table_data, colWidths=[70, 90, 60, 60, 45, 65, 65, 55, 70])
    table_style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F5597")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#2F5597")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F6FC")]),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ] + span_commands)

    table.setStyle(table_style)

    elements.append(Paragraph("Market Data", heading_style))
    elements.append(Spacer(1, 0.2 * cm))
    elements.append(table)

    # Footer
    elements.append(Spacer(1, 1 * cm))
    elements.append(Paragraph(
        "This report is generated automatically using market data and AI analytics.",
        subtitle_style
    ))

    doc.build(elements)
