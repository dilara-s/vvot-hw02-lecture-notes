from html import escape
from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate


fonts = Path("/usr/share/fonts/truetype/dejavu")
if fonts.is_dir():
    regular, bold = fonts / "DejaVuSans.ttf", fonts / "DejaVuSans-Bold.ttf"
else:
    fonts = Path("/System/Library/Fonts/Supplemental")
    regular, bold = fonts / "Arial.ttf", fonts / "Arial Bold.ttf"

pdfmetrics.registerFont(TTFont("Body", str(regular)))
pdfmetrics.registerFont(TTFont("Bold", str(bold)))
purple = HexColor("#6048ce")
ink = HexColor("#202338")


def frame(canvas, doc):
    w, h = A4
    canvas.saveState()
    canvas.setFillColor(purple)
    canvas.roundRect(56, h - 54, 18, 18, 4, fill=1, stroke=0)
    canvas.setStrokeColor(HexColor("#ffffff"))

    for y, length in [(42, 10), (45, 10), (48, 6)]:
        canvas.line(60, h - y, 60 + length, h - y)

    canvas.setFont("Bold", 9)
    canvas.drawString(83, h - 48, "КОНСПЕКТ ЛЕКЦИИ")
    canvas.setStrokeColor(HexColor("#e2def3"))
    canvas.line(56, 49, w - 56, 49)
    canvas.setFont("Body", 9)
    canvas.drawRightString(w - 56, 30, f"Страница {doc.page}")
    canvas.restoreState()


def make_pdf(title, notes):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, title=title,
        leftMargin=50, rightMargin=50,
        topMargin=72, bottomMargin=60,
    )

    heading = ParagraphStyle(
        "Title", fontName="Bold", fontSize=23,
        leading=30, textColor=ink, spaceAfter=12,
    )
    sub = ParagraphStyle(
        "Section", fontName="Bold", fontSize=14,
        leading=20, textColor=purple, spaceBefore=10,
        spaceAfter=6, keepWithNext=True,
    )
    body = ParagraphStyle(
        "Text", fontName="Body", fontSize=11,
        leading=17, textColor=ink, spaceAfter=8,
    )

    blocks = [Paragraph(escape(title), heading)]

    for line in notes.splitlines():
        line = line.strip()
        if line:
            style = sub if line.startswith("##") else body
            blocks.append(Paragraph(escape(line.lstrip("# ")), style))

    doc.build(blocks, onFirstPage=frame, onLaterPages=frame)
    return buffer.getvalue()
