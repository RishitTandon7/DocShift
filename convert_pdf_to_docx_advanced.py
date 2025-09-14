import os
import fitz  # pymupdf
import pdfplumber
import tabula
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_BREAK

def kill_word_if_open():
    import platform
    if platform.system() == "Windows":
        import subprocess
        try:
            subprocess.run("taskkill /f /im WINWORD.EXE", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            print(f"Could not close Word: {e}")

def add_page_break(doc):
    paragraph = doc.add_paragraph()
    run = paragraph.add_run()
    run.add_break(WD_BREAK.PAGE)

def add_styled_paragraph(doc, text_spans):
    paragraph = doc.add_paragraph()
    for span in text_spans:
        run = paragraph.add_run(span['text'])
        font = run.font
        font.name = span.get('font', 'Times New Roman')
        font.size = Pt(span.get('size', 12))
        color = span.get('color', 0)
        r = (color >> 16) & 255
        g = (color >> 8) & 255
        b = color & 255
        font.color.rgb = RGBColor(r, g, b)

def add_image(doc, image_path):
    try:
        doc.add_picture(image_path, width=Inches(6))
    except Exception as e:
        print(f"Failed to add image {image_path}: {e}")

def add_table(doc, table):
    if not table:
        return
    # Strip all cells
    table = [[str(cell).strip() if cell is not None else "" for cell in row] for row in table]
    first_row = table[0]
    is_header = all(cell != "" for cell in first_row)

    if is_header:
        header = first_row
        rows = table[1:]
    else:
        header = [f"Column {i+1}" for i in range(len(first_row))]
        rows = table

    doc_table = doc.add_table(rows=1 + len(rows), cols=len(header))
    hdr_cells = doc_table.rows[0].cells
    for i, head in enumerate(header):
        hdr_cells[i].text = head
    for r_idx, row in enumerate(rows):
        row_cells = doc_table.rows[r_idx + 1].cells
        for c_idx, cell in enumerate(row):
            row_cells[c_idx].text = cell

def pdf_to_docx_advanced(pdf_path, docx_path, images_dir):
    doc = Document()
    os.makedirs(images_dir, exist_ok=True)

    pdf_doc = fitz.open(pdf_path)
    pdf_plumber = pdfplumber.open(pdf_path)

    for page_num in range(len(pdf_doc)):
        page = pdf_doc[page_num]
        page_plumber = pdf_plumber.pages[page_num]

        # Extract text blocks with styling
        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            if block['type'] == 0:  # text block
                for line in block["lines"]:
                    add_styled_paragraph(doc, line["spans"])

        # Extract images
        images = page.get_images()
        for img_index, img in enumerate(images):
            xref = img[0]
            pix = fitz.Pixmap(pdf_doc, xref)
            img_path = os.path.join(images_dir, f"page_{page_num+1}_img_{img_index+1}.png")
            if pix.n - pix.alpha < 4:
                pix.save(img_path)
            else:
                pix0 = fitz.Pixmap(fitz.csRGB, pix)
                pix0.save(img_path)
                pix0 = None
            pix = None
            add_image(doc, img_path)

        # Extract tables using pdfplumber and tabula
        tables = []
        try:
            tables = page_plumber.extract_tables()
        except Exception as e:
            print(f"Error extracting tables with pdfplumber on page {page_num+1}: {e}")

        tabula_tables = []
        try:
            tabula_tables = tabula.read_pdf(pdf_path, pages=page_num+1, multiple_tables=True, encoding='cp1252', lattice=True)
        except Exception as e:
            print(f"Error extracting tables with tabula on page {page_num+1}: {e}")

        combined_tables = [df.values.tolist() for df in tabula_tables if not df.empty]
        if not combined_tables:
            combined_tables = tables

        for table in combined_tables:
            add_table(doc, table)

        # Add page break except after last page
        if page_num < len(pdf_doc) - 1:
            add_page_break(doc)

    pdf_plumber.close()
    pdf_doc.close()

    kill_word_if_open()
    doc.save(docx_path)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
    else:
        pdf_path = r"D:\ResAI\CHH35-LungCancer.pdf"
    docx_path = "output_advanced.docx"
    images_dir = "images"
    pdf_to_docx_advanced(pdf_path, docx_path, images_dir)
    print("✅ Advanced PDF to DOCX conversion complete.")

