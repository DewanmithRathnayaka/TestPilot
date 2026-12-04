"""
TestPilot PDF Report Generation Service
Generates clean, multi-page PDF testing reports directly from persisted SQLite
TestExecution, Project, and TestCaseResultRecord objects using ReportLab.

Security & Reliability Guarantees:
- Generates PDFs strictly in-memory via io.BytesIO (no temp files on disk).
- Escapes all untrusted user-supplied text before rendering ReportLab Paragraphs.
- Never executes any uploaded project code during report generation.
- Never exposes secrets, JWTs, or internal server filesystem paths.
"""
import io
from datetime import datetime, timezone
from typing import List
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import HorizontalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.project import Project
from app.models.test_execution import TestCaseResultRecord, TestExecution

MAX_REPORT_TEST_ROWS = 500
MAX_TRACEBACK_PREVIEW_CHARS = 3500


def _safe_text(value: object, fallback: str = "—") -> str:
    """Escapes XML/HTML special characters for safe ReportLab Paragraph rendering."""
    if value is None:
        return fallback
    text = str(value).strip()
    if not text:
        return fallback
    return escape(text)


def _compute_success_rate(passed: int, failed: int) -> float:
    """Matches Day 17 formula: Passed / (Passed + Failed) * 100."""
    denom = passed + failed
    if denom <= 0:
        return 0.0
    return round((passed / denom) * 100.0, 1)


def _build_visual_summary(
    passed: int,
    failed: int,
    skipped: int,
    errors: int,
) -> Drawing:
    """Creates a clean ReportLab horizontal bar chart of test outcomes."""
    drawing = Drawing(460, 115)
    drawing.add(
        String(
            0,
            100,
            "Test Outcome Distribution",
            fontName="Helvetica-Bold",
            fontSize=10,
            fillColor=colors.HexColor("#0f172a"),
        )
    )

    chart = HorizontalBarChart()
    chart.x = 65
    chart.y = 12
    chart.height = 78
    chart.width = 360
    chart.data = [[passed, failed, skipped, errors]]
    chart.categoryAxis.categoryNames = ["Passed", "Failed", "Skipped", "Error"]
    chart.categoryAxis.labels.fontSize = 8
    chart.valueAxis.valueMin = 0
    max_val = max(passed, failed, skipped, errors, 1)
    chart.valueAxis.valueMax = max_val + max(1, int(max_val * 0.2))
    chart.valueAxis.valueStep = max(1, (max_val + 3) // 4)
    chart.valueAxis.labels.fontSize = 8

    chart.bars[0].fillColor = colors.HexColor("#4f46e5")
    chart.bars[(0, 0)].fillColor = colors.HexColor("#10b981")
    chart.bars[(0, 1)].fillColor = colors.HexColor("#f43f5e")
    chart.bars[(0, 2)].fillColor = colors.HexColor("#f59e0b")
    chart.bars[(0, 3)].fillColor = colors.HexColor("#8b5cf6")

    drawing.add(chart)
    return drawing


def _draw_footer(canvas, doc) -> None:
    """Renders consistent page number and TestPilot footer on every PDF page."""
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#e2e8f0"))
    canvas.line(18 * mm, 16 * mm, A4[0] - 18 * mm, 16 * mm)

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(
        18 * mm,
        11 * mm,
        "TestPilot – Stored Execution Results Report (Automated Software Testing Platform)",
    )
    canvas.drawRightString(A4[0] - 18 * mm, 11 * mm, f"Page {doc.page}")
    canvas.restoreState()


def generate_execution_pdf(
    execution: TestExecution,
    project: Project,
    test_cases: List[TestCaseResultRecord],
) -> bytes:
    """
    Generates an in-memory PDF report for a validated TestExecution record.
    Returns raw PDF bytes.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title=f"TestPilot Report #{execution.id}",
        author="TestPilot Automated Software Testing Platform",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )
    brand_style = ParagraphStyle(
        "BrandHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        textColor=colors.HexColor("#4f46e5"),
        spaceAfter=2,
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextSafe",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#334155"),
    )
    cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#1e293b"),
    )
    code_style = ParagraphStyle(
        "TracebackBlock",
        fontName="Courier",
        fontSize=7.5,
        leading=9.5,
        textColor=colors.HexColor("#1e293b"),
        backColor=colors.HexColor("#f8fafc"),
    )

    story = []
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    exec_time = (
        execution.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
        if execution.created_at
        else "—"
    )
    proj_created = (
        project.created_at.strftime("%Y-%m-%d %H:%M:%S UTC")
        if project.created_at
        else "—"
    )
    success_rate = _compute_success_rate(execution.passed_tests, execution.failed_tests)

    # A. Report Header
    story.append(Paragraph("TESTPILOT", brand_style))
    story.append(Paragraph("Automated Software Testing Report", title_style))
    story.append(
        Paragraph(
            f"Report ID: RPT-{execution.id} &nbsp;|&nbsp; Execution ID: #{execution.id} &nbsp;|&nbsp; Generated: {generated_at}",
            body_style,
        )
    )
    story.append(Spacer(1, 8))

    # B. Project Information & C. Execution Information
    story.append(Paragraph("1. Project &amp; Execution Information", section_style))
    meta_rows = [
        [
            Paragraph("<b>Project Name</b>", cell_style),
            Paragraph(_safe_text(project.name), cell_style),
            Paragraph("<b>Execution ID</b>", cell_style),
            Paragraph(f"#{execution.id}", cell_style),
        ],
        [
            Paragraph("<b>Project ID</b>", cell_style),
            Paragraph(f"#{project.id}", cell_style),
            Paragraph("<b>Execution Date</b>", cell_style),
            Paragraph(_safe_text(exec_time), cell_style),
        ],
        [
            Paragraph("<b>Language</b>", cell_style),
            Paragraph(_safe_text(project.language), cell_style),
            Paragraph("<b>Execution Status</b>", cell_style),
            Paragraph(_safe_text(execution.status.upper()), cell_style),
        ],
        [
            Paragraph("<b>Project Created</b>", cell_style),
            Paragraph(_safe_text(proj_created), cell_style),
            Paragraph("<b>Duration / Exit Code</b>", cell_style),
            Paragraph(
                f"{execution.duration_seconds}s (Exit: {execution.exit_code if execution.exit_code is not None else 'N/A'})",
                cell_style,
            ),
        ],
        [
            Paragraph("<b>Description</b>", cell_style),
            Paragraph(_safe_text(project.description, "No description provided"), cell_style),
            Paragraph("", cell_style),
            Paragraph("", cell_style),
        ],
    ]
    meta_table = Table(meta_rows, colWidths=[30 * mm, 60 * mm, 32 * mm, 52 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#cbd5e1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
                ("SPAN", (1, 4), (3, 4)),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)

    if execution.error_message:
        story.append(Spacer(1, 6))
        story.append(
            Paragraph(
                f"<b>Diagnostic / Runner Notice:</b> {_safe_text(execution.error_message)}",
                body_style,
            )
        )

    # D. Execution Summary
    story.append(Paragraph("2. Execution Summary", section_style))
    summary_rows = [
        [
            Paragraph("<b>Total Tests</b>", cell_style),
            Paragraph("<b>Passed</b>", cell_style),
            Paragraph("<b>Failed</b>", cell_style),
            Paragraph("<b>Skipped</b>", cell_style),
            Paragraph("<b>Errors</b>", cell_style),
            Paragraph("<b>Success Rate</b>", cell_style),
        ],
        [
            Paragraph(str(execution.total_tests), cell_style),
            Paragraph(f"<font color='#059669'><b>{execution.passed_tests}</b></font>", cell_style),
            Paragraph(f"<font color='#e11d48'><b>{execution.failed_tests}</b></font>", cell_style),
            Paragraph(f"<font color='#d97706'><b>{execution.skipped_tests}</b></font>", cell_style),
            Paragraph(f"<font color='#7c3aed'><b>{execution.error_tests}</b></font>", cell_style),
            Paragraph(f"<b>{success_rate:.1f}%</b>", cell_style),
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[29 * mm] * 6)
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#cbd5e1")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 8))

    # E. Visual Summary Chart
    story.append(
        _build_visual_summary(
            execution.passed_tests,
            execution.failed_tests,
            execution.skipped_tests,
            execution.error_tests,
        )
    )

    # F. Individual Test Results
    story.append(Paragraph("3. Individual Test Results", section_style))
    if not test_cases:
        story.append(
            Paragraph(
                "No individual test case records were stored for this execution.",
                body_style,
            )
        )
    else:
        rendered_cases = test_cases[:MAX_REPORT_TEST_ROWS]
        table_data = [
            [
                Paragraph("<b>Test Name</b>", cell_style),
                Paragraph("<b>Outcome</b>", cell_style),
                Paragraph("<b>Duration</b>", cell_style),
                Paragraph("<b>Failure Message</b>", cell_style),
            ]
        ]
        outcome_color_map = {
            "passed": "#059669",
            "failed": "#e11d48",
            "skipped": "#d97706",
            "error": "#7c3aed",
        }
        for tc in rendered_cases:
            color_hex = outcome_color_map.get(tc.outcome.lower(), "#334155")
            table_data.append(
                [
                    Paragraph(f"<b>{_safe_text(tc.name)}</b><br/><font size='7' color='#64748b'>{_safe_text(tc.file)}</font>", cell_style),
                    Paragraph(f"<font color='{color_hex}'><b>{_safe_text(tc.outcome.upper())}</b></font>", cell_style),
                    Paragraph(f"{tc.duration_seconds}s", cell_style),
                    Paragraph(_safe_text(tc.failure_message, "—"), cell_style),
                ]
            )

        tc_table = Table(
            table_data,
            colWidths=[64 * mm, 24 * mm, 22 * mm, 64 * mm],
            repeatRows=1,
        )
        tc_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#cbd5e1")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e8f0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(tc_table)

        if len(test_cases) > MAX_REPORT_TEST_ROWS:
            story.append(Spacer(1, 4))
            story.append(
                Paragraph(
                    f"Note: Showing first {MAX_REPORT_TEST_ROWS} of {len(test_cases)} stored test cases.",
                    body_style,
                )
            )

    # G. Failure Details
    failed_cases = [
        tc for tc in test_cases if tc.outcome.lower() in ("failed", "error")
    ][:MAX_REPORT_TEST_ROWS]
    if failed_cases:
        story.append(Paragraph("4. Failure &amp; Error Details", section_style))
        for tc in failed_cases:
            story.append(
                Paragraph(
                    f"<b>{_safe_text(tc.nodeid)}</b> ({_safe_text(tc.outcome.upper())})",
                    body_style,
                )
            )
            if tc.failure_message:
                story.append(
                    Paragraph(
                        f"<font color='#e11d48'>Message: {_safe_text(tc.failure_message)}</font>",
                        cell_style,
                    )
                )
            if tc.traceback:
                tb_text = tc.traceback[:MAX_TRACEBACK_PREVIEW_CHARS]
                story.append(Preformatted(tb_text, code_style, maxLineLength=95))
            story.append(Spacer(1, 6))

    doc.build(story, onFirstPage=_draw_footer, onLaterPages=_draw_footer)
    return buffer.getvalue()
