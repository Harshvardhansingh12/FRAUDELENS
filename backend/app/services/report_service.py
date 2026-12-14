import asyncio
import io
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.scan import ScanResultResponse


def _build_pdf_sync(scan: ScanResultResponse) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"FraudLens AI Report - {scan.id or 'Analysis'}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "FLTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "FLSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    h2_style = ParagraphStyle(
        "FLH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#065F46"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "FLBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
    )

    risk_color_map = {
        "high": "#DC2626",
        "suspicious": "#D97706",
        "low": "#059669",
        "insufficient_evidence": "#475569",
    }
    risk_hex = risk_color_map.get(scan.risk_level, "#475569")

    story = [
        Paragraph("FraudLens AI — Scam Analysis Report", title_style),
        Paragraph("Detect. Understand. Stay Protected. | Automated Security Decision-Support Report", subtitle_style),
    ]

    summary_data = [
        ["Scan ID", str(scan.id or "Ephemeral (Not Saved)")],
        ["Scan Date (UTC)", scan.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")],
        ["Input Channel", scan.scan_type.upper()],
        ["Risk Score", f"{scan.risk_score} / 100"],
        ["Classification", scan.risk_level.replace("_", " ").upper()],
        ["Category", scan.scam_category.replace("_", " ").title()],
        ["Model Version", scan.model_version],
    ]
    summary_table = Table(summary_data, colWidths=[45 * mm, 125 * mm])
    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0F172A")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("TEXTCOLOR", (1, 4), (1, 4), colors.HexColor(risk_hex)),
            ("FONTNAME", (1, 4), (1, 4), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.extend([summary_table, Spacer(1, 8)])

    story.append(Paragraph("Sanitized Content Preview", h2_style))
    story.append(Paragraph(escape(scan.sanitized_input[:1200] or "(empty)"), body_style))

    story.append(Paragraph("Analysis Explanation", h2_style))
    story.append(Paragraph(escape(scan.explanation), body_style))

    story.append(Paragraph("Detected Red Flags", h2_style))
    if scan.red_flags:
        for flag in scan.red_flags:
            line = f"<b>[{escape(flag.severity.upper())}] {escape(flag.type)}</b>: {escape(flag.description)} (Evidence: <i>{escape(flag.evidence)}</i>)"
            story.append(Paragraph(f"• {line}", body_style))
    else:
        story.append(Paragraph("• No specific fraud indicators matched.", body_style))

    story.append(Paragraph("Available Evidence & Component Scores", h2_style))
    comp = scan.components
    comp_line = (
        f"ML Score: {comp.ml_score if comp.ml_score is not None else 'N/A'} | "
        f"Rule Score: {comp.rule_score if comp.rule_score is not None else 'N/A'} | "
        f"AI Score: {comp.ai_score if comp.ai_score is not None else 'N/A'} | "
        f"URL Score: {comp.url_score if comp.url_score is not None else 'N/A'} | "
        f"Coverage: {int(round(comp.analysis_coverage * 100))}%"
    )
    story.append(Paragraph(escape(comp_line), body_style))
    for ev in scan.available_evidence:
        story.append(Paragraph(f"• {escape(ev)}", body_style))

    story.append(Paragraph("Recommended Safety Actions", h2_style))
    for rec in scan.recommended_actions:
        story.append(Paragraph(f"• {escape(rec)}", body_style))

    story.append(Paragraph("Analysis Limitations", h2_style))
    for lim in scan.limitations:
        story.append(Paragraph(f"• {escape(lim)}", body_style))

    story.append(Paragraph("Disclaimer", h2_style))
    story.append(
        Paragraph(
            "This report is an automated heuristic and contextual risk assessment, NOT a calibrated probability of fraud or a guarantee of safety. "
            "FraudLens AI does not automatically submit reports to law enforcement. In India, report cybercrime at cybercrime.gov.in or call 1930.",
            subtitle_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()


async def generate_scan_pdf(scan: ScanResultResponse) -> bytes:
    return await asyncio.to_thread(_build_pdf_sync, scan)
