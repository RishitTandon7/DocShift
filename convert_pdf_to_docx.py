import os
import sys
import re
import json
import fitz  # pymupdf
import pdfplumber
import tabula
import pypandoc
import platform

def is_colab():
    try:
        import google.colab
        return True
    except ImportError:
        return False

def kill_word_if_open():
    """Kill MS Word if it is running (prevents DOCX lock errors). Only on Windows and not in Colab."""
    if platform.system() == "Windows" and not is_colab():
        import subprocess
        try:
            subprocess.run("taskkill /f /im WINWORD.EXE", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            print(f"Could not close Word: {e}")

def table_to_markdown(table):
    if not table:
        return ""
    # Strip all cells
    table = [[str(cell).strip() if cell is not None else "" for cell in row] for row in table]
    first_row = table[0]
    is_header = all(cell != "" for cell in first_row)

    if is_header:
        header = first_row
        rows = table[1:]
    else:
        num_cols = len(first_row)
        header = [f"Column {i+1}" for i in range(num_cols)]
        rows = table

    # Determine alignment per column
    num_cols = len(header)
    alignments = []
    for col in range(num_cols):
        col_values = [row[col] for row in rows if col < len(row) and row[col] != ""]
        if all(val.replace('.', '').replace('-', '').replace(',', '').isdigit() for val in col_values if val):
            alignments.append('right')
        else:
            alignments.append('left')

    # Process cells for math
    def process_cell(cell):
        if re.search(r'\\[a-zA-Z]|\^|_', cell):
            return f"${cell}$"
        return cell

    # Header
    md = "| " + " | ".join(process_cell(cell) for cell in header) + " |\n"
    # Separator with alignment
    sep = []
    for align in alignments:
        if align == 'left':
            sep.append(':---')
        elif align == 'right':
            sep.append('---:')
        else:
            sep.append(':---:')
    md += "| " + " | ".join(sep) + " |\n"
    # Rows
    for row in rows:
        row_padded = row + [""] * (num_cols - len(row))
        md += "| " + " | ".join(process_cell(cell) for cell in row_padded) + " |\n"
    return md

def pdf_to_markdown_and_json(pdf_path, output_md_path, output_json_path, images_dir):
    markdown_content = ""
    json_content = []

    doc = fitz.open(pdf_path)
    with pdfplumber.open(pdf_path) as pdf:
        for page_num in range(len(doc)):
            page_data = {"page": page_num + 1, "content": []}

            # Add page break marker for DOCX conversion except first page
            if page_num > 0:
                markdown_content += "\n\\pagebreak\n\n"

            # Extract styled text
            page_fitz = doc[page_num]
            blocks = page_fitz.get_text("dict")["blocks"]
            for block in blocks:
                if block['type'] == 0:
                    for line in block["lines"]:
                        line_text = ""
                        spans_data = []
                        for span in line["spans"]:
                            line_text += span["text"]
                            spans_data.append({
                                "text": span["text"],
                                "font": span["font"],
                                "size": span["size"],
                                "color": span["color"],
                                "flags": span["flags"]
                            })
                        page_data["content"].append({"type": "text", "text": line_text, "spans": spans_data})

            # Extract images
            images = doc.get_page_images(page_num)
            for img_num, img in enumerate(images):
                xref = img[0]
                pix = fitz.Pixmap(doc, xref)
                img_path = os.path.join(images_dir, f"page_{page_num+1}_img_{img_num+1}.png")

                if pix.n - pix.alpha < 4:
                    pix.save(img_path)
                else:
                    pix0 = fitz.Pixmap(fitz.csRGB, pix)
                    pix0.save(img_path)
                    pix0 = None
                pix = None

                page_data["content"].append({"type": "image", "src": img_path})

            # Extract tables
            tables = []
            try:
                tables = pdf.pages[page_num].extract_tables()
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
                if table:
                    markdown_table = table_to_markdown(table)
                    page_data["content"].append({"type": "table", "markdown": markdown_table})

            json_content.append(page_data)

            # Markdown building
            text = page_fitz.get_text()
            if text:
                markdown_content += text + "\n\n"

            for table in combined_tables:
                if table:
                    markdown_table = table_to_markdown(table)
                    markdown_content += markdown_table + "\n\n"

            for item in page_data["content"]:
                if item["type"] == "image":
                    markdown_content += f"![Image]({item['src']})\n\n"

    doc.close()

    with open(output_md_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)

    with open(output_json_path, 'w', encoding='utf-8') as f:
        json.dump(json_content, f, indent=4)

def markdown_to_docx(md_path, docx_path):
    kill_word_if_open()  # close Word if open on Windows
    try:
        pypandoc.convert_file(md_path, 'docx', outputfile=docx_path)
    except OSError:
        print("Pandoc not found. Downloading pandoc...")
        pypandoc.download_pandoc()
        pypandoc.convert_file(md_path, 'docx', outputfile=docx_path)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Convert PDF to Markdown, JSON, and DOCX preserving page structure.")
    parser.add_argument("--pdf", required=True, help="Input PDF file path")
    parser.add_argument("--md", required=True, help="Output Markdown file path")
    parser.add_argument("--json", required=True, help="Output JSON file path")
    parser.add_argument("--docx", required=True, help="Output DOCX file path")
    parser.add_argument("--images", required=True, help="Directory to save extracted images")
    args = parser.parse_args()

    os.makedirs(args.images, exist_ok=True)

    pdf_to_markdown_and_json(args.pdf, args.md, args.json, args.images)
    markdown_to_docx(args.md, args.docx)
    print("✅ Conversion complete. Check the output files.")

if __name__ == "__main__":
    main()

