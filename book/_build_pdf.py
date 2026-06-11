#!/usr/bin/env python
"""Render the stitched Internodal Communication manuscript to a single PDF."""
import re
import html
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, HRFlowable,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

SRC = "Internodal-Communication-FULL.md"
OUT = "InternodalCommunication.pdf"

# Register real TrueType fonts (Greek-capable, unlike built-in Times-Roman)
FD = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("Serif", FD + r"\times.ttf"))
pdfmetrics.registerFont(TTFont("Serif-Bold", FD + r"\timesbd.ttf"))
pdfmetrics.registerFont(TTFont("Serif-Italic", FD + r"\timesi.ttf"))
pdfmetrics.registerFont(TTFont("Serif-BoldItalic", FD + r"\timesbi.ttf"))
pdfmetrics.registerFont(TTFont("Mono", FD + r"\consola.ttf"))
pdfmetrics.registerFontFamily(
    "Serif", normal="Serif", bold="Serif-Bold",
    italic="Serif-Italic", boldItalic="Serif-BoldItalic")

SERIF, SERIF_B, SERIF_I, MONO = "Serif", "Serif-Bold", "Serif-Italic", "Mono"

INK = HexColor("#1a1a1a")
RULE = HexColor("#999999")

styles = getSampleStyleSheet()

body = ParagraphStyle(
    "Body", parent=styles["Normal"], fontName=SERIF,
    fontSize=11, leading=16, alignment=TA_JUSTIFY, spaceAfter=8,
    textColor=INK,
)
h1 = ParagraphStyle(
    "H1", parent=styles["Heading1"], fontName=SERIF_B,
    fontSize=22, leading=26, spaceBefore=12, spaceAfter=14,
    textColor=INK, alignment=TA_LEFT,
)
h2 = ParagraphStyle(
    "H2", parent=styles["Heading2"], fontName=SERIF_B,
    fontSize=15, leading=19, spaceBefore=14, spaceAfter=8, textColor=INK,
)
h3 = ParagraphStyle(
    "H3", parent=styles["Heading3"], fontName=SERIF_I,
    fontSize=12, leading=16, spaceBefore=10, spaceAfter=6, textColor=INK,
)
quote = ParagraphStyle(
    "Quote", parent=body, fontName=SERIF_I,
    leftIndent=24, rightIndent=24, textColor=HexColor("#333333"),
)
bullet = ParagraphStyle(
    "Bullet", parent=body, leftIndent=20, bulletIndent=8, spaceAfter=4,
)
title_style = ParagraphStyle(
    "BookTitle", parent=styles["Title"], fontName=SERIF_B,
    fontSize=30, leading=36, alignment=TA_CENTER, textColor=INK,
)
subtitle_style = ParagraphStyle(
    "BookSub", parent=styles["Normal"], fontName=SERIF_I,
    fontSize=14, leading=20, alignment=TA_CENTER, textColor=HexColor("#444444"),
)


def inline(text):
    """Convert markdown inline formatting to reportlab markup."""
    text = html.escape(text)
    # bold **x** / __x__
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"__(.+?)__", r"<b>\1</b>", text)
    # italic *x* / _x_
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"(?<!_)_(?!_)(.+?)(?<!_)_(?!_)", r"<i>\1</i>", text)
    # inline code
    text = re.sub(r"`(.+?)`", r'<font face="Mono">\1</font>', text)
    return text


def build():
    with open(SRC, encoding="utf-8") as f:
        lines = f.read().split("\n")

    story = []
    # Title page
    story.append(Spacer(1, 2.2 * inch))
    story.append(Paragraph("Internodal Communication", title_style))
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph(
        "A Grammar of Meaning and Understanding in Communication",
        subtitle_style))
    story.append(Spacer(1, 0.6 * inch))
    story.append(Paragraph("Ian Lawrence Jones", subtitle_style))
    story.append(PageBreak())

    seen_title = False  # skip the first H1 (duplicate of title page)
    i = 0
    para_buf = []

    def flush():
        if para_buf:
            story.append(Paragraph(inline(" ".join(para_buf)), body))
            para_buf.clear()

    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()

        if not stripped:
            flush()
            i += 1
            continue

        # horizontal rule
        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            flush()
            story.append(Spacer(1, 4))
            story.append(HRFlowable(width="40%", thickness=0.6, color=RULE,
                                    spaceBefore=4, spaceAfter=10,
                                    hAlign="CENTER"))
            i += 1
            continue

        # headings
        m = re.match(r"(#{1,6})\s+(.*)", stripped)
        if m:
            flush()
            level = len(m.group(1))
            txt = m.group(2).strip()
            if level == 1:
                if not seen_title:
                    seen_title = True
                    i += 1
                    continue  # drop duplicate book title
                story.append(PageBreak())
                story.append(Paragraph(inline(txt), h1))
            elif level == 2:
                story.append(Paragraph(inline(txt), h2))
            else:
                story.append(Paragraph(inline(txt), h3))
            i += 1
            continue

        # blockquote
        if stripped.startswith(">"):
            flush()
            q = re.sub(r"^>\s?", "", stripped)
            story.append(Paragraph(inline(q), quote))
            i += 1
            continue

        # list item
        m = re.match(r"[-*+]\s+(.*)", stripped)
        if m:
            flush()
            story.append(Paragraph(inline(m.group(1)), bullet,
                                   bulletText="•"))
            i += 1
            continue
        m = re.match(r"(\d+)\.\s+(.*)", stripped)
        if m:
            flush()
            story.append(Paragraph(inline(m.group(2)), bullet,
                                   bulletText=m.group(1) + "."))
            i += 1
            continue

        # normal paragraph text (accumulate)
        para_buf.append(stripped)
        i += 1

    flush()

    doc = SimpleDocTemplate(
        OUT, pagesize=letter,
        leftMargin=1.1 * inch, rightMargin=1.1 * inch,
        topMargin=1.0 * inch, bottomMargin=1.0 * inch,
        title="Internodal Communication",
        author="Ian Lawrence Jones",
    )

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont(SERIF, 9)
        canvas.setFillColor(HexColor("#666666"))
        canvas.drawCentredString(letter[0] / 2, 0.6 * inch,
                                 str(d.page))
        canvas.restoreState()

    doc.build(story, onFirstPage=lambda c, d: None, onLaterPages=footer)
    print("Wrote", OUT)


if __name__ == "__main__":
    build()
