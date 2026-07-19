# pipeline/newsletter/exporter.py
"""Export newsletter to docx / xlsx / pptx formats.

Libraries:
  - python-docx  for .docx
  - openpyxl     for .xlsx
  - python-pptx   for .pptx
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from pptx import Presentation
from pptx.util import Inches as PptxInches, Pt as PptxPt
from pptx.dml.color import RGBColor as PptxRGBColor

from pipeline.newsletter.assembler import (
    NewsletterData,
    DealSection,
    WorthWatchingItem,
)
from pipeline.utils.logger import get_logger

logger = get_logger(__name__)

# ── Tier colours ───────────────────────────────────────────────────────────────

_TIER_FILL = {
    "tier1": "C6EFCE",  # green
    "tier2": "FFEB9C",  # yellow
    "tier3": "FFFFFF",  # white
}

_TIER_TEXT = {
    "tier1": "276221",
    "tier2": "9C5700",
    "tier3": "000000",
}


# ── DOCX ──────────────────────────────────────────────────────────────────────


def _add_hyperlink(paragraph, url: str, text: str) -> None:
    """Add a hyperlink to a paragraph."""
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rStyle = OxmlElement("w:rStyle")
    rStyle.set(qn("w:val"), "Hyperlink")
    rPr.append(rStyle)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def _shade_cell(cell, fill_hex: str, text_hex: str) -> None:
    """Apply background fill and text colour to a table cell."""
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)
    for para in cell.paragraphs:
        for run in para.runs:
            run.font.color.rgb = RGBColor.from_string(text_hex)


def export_docx(newsletter: NewsletterData, output_dir: Path) -> Path:
    """Export newsletter to .docx."""
    doc = Document()

    # Title
    title = doc.add_heading("FMCG Deals Intelligence", level=1)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Metadata
    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_run = meta.add_run(
        f"Week of {newsletter.period_start} – {newsletter.period_end}  |  "
        f"Published: {newsletter.published_date}"
    )
    meta_run.italic = True
    meta_run.font.size = Pt(10)

    doc.add_paragraph()

    # Summary stats
    stats = doc.add_paragraph()
    stats.add_run(f"{newsletter.total_deals} deals this week  |  ").bold = True
    stats.add_run(
        f"Tier-1: {newsletter.tier1_count}  "
        f"Tier-2: {newsletter.tier2_count}  "
        f"Tier-3+: {newsletter.tier3_count}"
    )

    doc.add_paragraph()
    doc.add_paragraph("─" * 55)

    # Zero-results state
    if newsletter.is_empty:
        doc.add_heading("No Qualifying Deals Found", level=2)
        doc.add_paragraph(
            "No FMCG M&A, investment, or funding deal activity was found in the "
            "last 7 days across monitored sources."
        )
        doc.add_paragraph(
            "This is a valid outcome — FMCG deal flow varies by week. "
            "The next scheduled pipeline run will attempt to refresh this data."
        )
        doc.add_paragraph()
        doc.add_paragraph(
            "Monitored sources: Economic Times, Livemint, Business Standard, "
            "Food Dive, Just Food, Unilever Press Releases, Nestlé Media, "
            "plus NewsAPI."
        )
        doc.add_paragraph("─" * 55)
    else:
        # Deal sections
        for i, deal in enumerate(newsletter.deal_sections, 1):
            # Deal heading
            doc.add_heading(f"Deal {i}: {deal.title}", level=2)

            # Details table — 7 rows, 2 cols (label | value)
            table = doc.add_table(rows=7, cols=2)
            table.style = "Table Grid"

            source_note = "1 outlet" if deal.source_count <= 1 else f"{deal.source_count} outlets"
            rows_data = [
                ("Companies", deal.companies_str),
                ("Deal Type", deal.deal_type),
                ("Value", deal.deal_value),
                ("Date", deal.published_date),
                ("Source", deal.source),
                ("Credibility", f"{deal.tier_label.upper()} (Tier {deal.tier_score})"),
                ("Corroboration", source_note),
            ]

            for row_idx, (label, value) in enumerate(rows_data):
                row = table.rows[row_idx]
                label_cell = row.cells[0]
                label_cell.text = label
                for para in label_cell.paragraphs:
                    for run in para.runs:
                        run.font.bold = True

                value_cell = row.cells[1]
                value_cell.text = value

                if label == "Credibility":
                    fill_color = _TIER_FILL.get(deal.tier_label, "FFFFFF")
                    text_color = _TIER_TEXT.get(deal.tier_label, "000000")
                    _shade_cell(value_cell, fill_color, text_color)

            summary_para = doc.add_paragraph()
            summary_para.add_run("Summary: ").bold = True
            summary_para.add_run(deal.summary)

            url_para = doc.add_paragraph()
            url_para.add_run("Link: ")
            _add_hyperlink(url_para, deal.url, deal.url)

            doc.add_paragraph("─" * 55)

    # Worth Watching (only shown when there are actual deals)
    if newsletter.worth_watching:
        doc.add_heading("Worth Watching", level=2)
        doc.add_paragraph(
            "(Monitor these for updates — lower credibility tier, or a single-source "
            "story that hasn't been corroborated by a second outlet yet)"
        )
        for ww in newsletter.worth_watching:
            source_note = "1 outlet" if ww.source_count <= 1 else f"{ww.source_count} outlets"
            ww_para = doc.add_paragraph(style="List Bullet")
            ww_para.add_run(f"{ww.title} — {ww.source} [{ww.tier_label.upper()}] ({source_note})")

    # Footer
    doc.add_paragraph()
    footer = doc.add_paragraph()
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_run = footer.add_run(
        "Generated by FMCG Deal Intelligence Agent | "
        "Data sources: see scored_deals.csv"
    )
    footer_run.font.size = Pt(8)
    footer_run.italic = True

    path = output_dir / "fmcg_deals_newsletter.docx"
    doc.save(str(path))
    logger.info(f"DOCX written to {path}")
    return path


# ── XLSX ───────────────────────────────────────────────────────────────────────


def export_xlsx(newsletter: NewsletterData, output_dir: Path) -> Path:
    """Export newsletter deals to .xlsx with colour-coded tier column."""
    wb = Workbook()

    # --- Main sheet ---
    ws = wb.active
    ws.title = "Deals"

    headers = [
        "Rank",
        "Title",
        "Companies",
        "Deal Type",
        "Value",
        "Date",
        "Source",
        "Domain",
        "Tier Label",
        "Tier Score",
        "Sources",
        "Summary",
        "URL",
    ]
    header_fill = PatternFill("solid", fgColor="4472C4")
    header_font = Font(bold=True, color="FFFFFF")

    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", wrap_text=True)

    for row_idx, deal in enumerate(newsletter.deal_sections, 2):
        row_data = [
            row_idx - 1,
            deal.title,
            deal.companies_str,
            deal.deal_type,
            deal.deal_value,
            deal.published_date,
            deal.source,
            deal.source_domain,
            deal.tier_label,
            deal.tier_score,
            deal.source_count,
            deal.summary,
            deal.url,
        ]
        tier_fill_color = _TIER_FILL.get(deal.tier_label, "FFFFFF")
        row_fill = PatternFill("solid", fgColor=tier_fill_color)

        for col, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_idx, column=col, value=value)
            cell.fill = row_fill
            if col in (9, 10):  # tier columns
                cell.font = Font(
                    bold=True, color=_TIER_TEXT.get(deal.tier_label, "000000")
                )
            if col == 12:  # summary — wrap
                cell.alignment = Alignment(wrap_text=True)

    # Column widths
    col_widths = [6, 35, 20, 12, 12, 12, 15, 20, 10, 10, 10, 50, 40]
    for i, width in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width

    ws.row_dimensions[1].height = 20
    ws.freeze_panes = "A2"

    # --- Worth Watching sheet ---
    if newsletter.worth_watching:
        ws_ww = wb.create_sheet("Worth Watching")
        ww_headers = ["Title", "Source", "Domain", "Tier", "Sources", "URL"]
        for col, h in enumerate(ww_headers, 1):
            cell = ws_ww.cell(row=1, column=col, value=h)
            cell.fill = header_fill
            cell.font = header_font

        for row_idx, ww in enumerate(newsletter.worth_watching, 2):
            for col, value in enumerate(
                [ww.title, ww.source, ww.source_domain, ww.tier_label, ww.source_count, ww.url], 1
            ):
                ws_ww.cell(row=row_idx, column=col, value=value)

    # --- Summary sheet ---
    ws_sum = wb.create_sheet("Summary")
    ws_sum["A1"] = "FMCG Deals Intelligence — Summary"
    ws_sum["A1"].font = Font(bold=True, size=14)
    ws_sum["A3"] = "Period"
    ws_sum["B3"] = f"{newsletter.period_start} to {newsletter.period_end}"
    ws_sum["A4"] = "Published"
    ws_sum["B4"] = newsletter.published_date
    ws_sum["A5"] = "Total Deals"
    ws_sum["B5"] = newsletter.total_deals
    ws_sum["A6"] = "Tier-1 Sources"
    ws_sum["B6"] = newsletter.tier1_count
    ws_sum["A7"] = "Tier-2 Sources"
    ws_sum["B7"] = newsletter.tier2_count
    ws_sum["A8"] = "Tier-3 / Other"
    ws_sum["B8"] = newsletter.tier3_count

    path = output_dir / "fmcg_deals_newsletter.xlsx"
    wb.save(str(path))
    logger.info(f"XLSX written to {path}")
    return path


# ── PPTX ──────────────────────────────────────────────────────────────────────


def _add_slide_title(slide, text: str) -> None:
    """Add a title text box to a slide."""
    txBox = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
    tf = txBox.text_frame
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = PptxPt(22)
    p.font.bold = True


def _add_body(slide, lines: list[str], top: float) -> None:
    """Add a bulleted text box to a slide."""
    txBox = slide.shapes.add_textbox(
        Inches(0.5), PptxInches(top), Inches(9), Inches(4.5)
    )
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
        p.text = f"• {line}"
        p.font.size = PptxPt(16)


def export_pptx(newsletter: NewsletterData, output_dir: Path) -> Path:
    """Export newsletter deals to .pptx — one slide per deal + summary slide."""
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(5.6)

    blank_layout = prs.slide_layouts[6]  # blank

    # Title slide
    slide = prs.slides.add_slide(blank_layout)
    _add_slide_title(slide, "FMCG Deals Intelligence")
    meta_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.5), Inches(9), Inches(2))
    meta_tf = meta_box.text_frame
    meta_tf.paragraphs[0].text = f"{newsletter.period_start} – {newsletter.period_end}"
    meta_tf.paragraphs[0].font.size = PptxPt(18)
    meta_tf.add_paragraph().text = (
        f"{newsletter.total_deals} deals  |  "
        f"Tier-1: {newsletter.tier1_count}  "
        f"Tier-2: {newsletter.tier2_count}  "
        f"Tier-3+: {newsletter.tier3_count}"
    )
    meta_tf.add_paragraph().text = f"Published: {newsletter.published_date}"

    # Deal slides
    for i, deal in enumerate(newsletter.deal_sections, 1):
        slide = prs.slides.add_slide(blank_layout)
        _add_slide_title(slide, f"Deal {i}: {deal.title}")

        # Tier badge
        tier_color = PptxRGBColor(
            int(_TIER_TEXT.get(deal.tier_label, "000000")[0:2], 16),
            int(_TIER_TEXT.get(deal.tier_label, "000000")[2:4], 16),
            int(_TIER_TEXT.get(deal.tier_label, "000000")[4:6], 16),
        )

        source_note = "1 outlet" if deal.source_count <= 1 else f"{deal.source_count} outlets"
        body_lines = [
            f"Companies: {deal.companies_str}",
            f"Deal Type: {deal.deal_type}",
            f"Value: {deal.deal_value}",
            f"Date: {deal.published_date}",
            f"Source: {deal.source} [{deal.tier_label.upper()}] — {source_note}",
            "",
            deal.summary,
        ]
        _add_body(slide, body_lines, top=1.3)

        # URL at bottom
        url_box = slide.shapes.add_textbox(
            Inches(0.5), PptxInches(5.0), Inches(9), Inches(0.4)
        )
        url_tf = url_box.text_frame
        url_p = url_tf.paragraphs[0]
        url_p.text = f"Source: {deal.url}"
        url_p.font.size = PptxPt(9)
        url_p.font.color.rgb = PptxRGBColor(0x00, 0x00, 0xCC)

    # Worth Watching slide
    if newsletter.worth_watching:
        slide = prs.slides.add_slide(blank_layout)
        _add_slide_title(slide, "Worth Watching")
        ww_lines = [
            f"{ww.title} — {ww.source} [{ww.tier_label.upper()}] "
            f"({'1 outlet' if ww.source_count <= 1 else f'{ww.source_count} outlets'})"
            for ww in newsletter.worth_watching
        ]
        _add_body(slide, ww_lines if ww_lines else ["No additional items."], top=1.3)

    path = output_dir / "fmcg_deals_newsletter.pptx"
    prs.save(str(path))
    logger.info(f"PPTX written to {path}")
    return path


# ── Public API ─────────────────────────────────────────────────────────────────


def export_newsletter(
    newsletter: NewsletterData, output_dir: str | Path
) -> dict[str, Path]:
    """
    Export newsletter to all three formats.
    Returns dict of {format: file_path}.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    paths: dict[str, Path] = {}
    paths["docx"] = export_docx(newsletter, output_dir)
    paths["xlsx"] = export_xlsx(newsletter, output_dir)
    paths["pptx"] = export_pptx(newsletter, output_dir)

    logger.info(f"Newsletter exported to {output_dir}")
    return paths
