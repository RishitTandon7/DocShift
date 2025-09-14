import json
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib import colors
import re

def parse_markdown_table(md_table):
    """Parse markdown table to list of lists."""
    lines = md_table.strip().split('\n')
    if len(lines) < 3:
        return []
    # Remove header separator
    rows = [lines[0]] + lines[2:]
    data = []
    for row in rows:
        cells = [cell.strip() for cell in row.split('|')[1:-1]]
        data.append(cells)
    return data

def json_to_pdf(json_path, pdf_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    doc = SimpleDocTemplate(pdf_path, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    for page in data:
        for item in page['content']:
            if item['type'] == 'text':
                text = item['text']
                if text.strip():
                    # For simplicity, use default style, but ideally apply spans
                    p = Paragraph(text, styles['Normal'])
                    story.append(p)
            elif item['type'] == 'image':
                img_path = item['src']
                try:
                    img = Image(img_path, width=4*inch, height=3*inch)
                    story.append(img)
                except:
                    pass  # Skip if image not found
            elif item['type'] == 'table':
                md_table = item['markdown']
                table_data = parse_markdown_table(md_table)
                if table_data:
                    table = Table(table_data)
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 14),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ]))
                    story.append(table)
                    story.append(Spacer(1, 12))
        story.append(PageBreak())

    doc.build(story)

if __name__ == "__main__":
    json_to_pdf("output.json", "generated.pdf")

