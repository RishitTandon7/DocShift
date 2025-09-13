import pypandoc
import os
from pathlib import Path
import fitz  # pymupdf
import json
import pdfplumber

def pdf_to_markdown(pdf_path, output_md_path, images_dir):
    markdown_content = ""
    json_content = []
    # Open with fitz for text and styling
    doc = fitz.open(pdf_path)
    # Open with pdfplumber for tables
    with pdfplumber.open(pdf_path) as pdf:
        for page_num in range(len(doc)):
            page_data = {"page": page_num + 1, "content": []}
            # Extract text blocks with styling using fitz
            page_fitz = doc[page_num]
            blocks = page_fitz.get_text("dict")["blocks"]
            for block in blocks:
                if block['type'] == 0:  # text block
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
            # Extract images using get_page_images
            images = doc.get_page_images(page_num)
            for img_num, img in enumerate(images):
                xref = img[0]
                pix = fitz.Pixmap(doc, xref)
                img_path = os.path.join(images_dir, f"page_{page_num+1}_img_{img_num+1}.png")
                if pix.n - pix.alpha < 4:  # can be saved as PNG
                    pix.save(img_path)
                else:  # convert CMYK to RGB first
                    pix0 = fitz.Pixmap(fitz.csRGB, pix)
                    pix0.save(img_path)
                    pix0 = None
                pix = None
                page_data["content"].append({"type": "image", "src": img_path})
            # Extract tables with pdfplumber and camelot
            page_plumber = pdf.pages[page_num]
            tables = page_plumber.extract_tables()
            # Extract tables with camelot for better accuracy
            try:
                camelot_tables = camelot.read_pdf(pdf_path, pages=str(page_num+1))
            except Exception as e:
                camelot_tables = []
            # Combine tables from both extractors
            combined_tables = tables + [table.df.values.tolist() for table in camelot_tables if not table.df.empty]
            for table in combined_tables:
                if table:
                    markdown_table = table_to_markdown(table)
                    page_data["content"].append({"type": "table", "markdown": markdown_table})
            json_content.append(page_data)

            # Also build markdown content for backward compatibility
            text = page_fitz.get_text()
            if text:
                markdown_content += text + "\n\n"
            for table in combined_tables:
                if table:
                    markdown_table = table_to_markdown(table)
                    markdown_content += markdown_table + "\n\n"
            # Images are already handled in JSON, add to markdown
            for item in page_data["content"]:
                if item["type"] == "image":
                    markdown_content += f"![Image]({item['src']})\n\n"

    doc.close()
    # Write Markdown
    with open(output_md_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)
    return json_content

def table_to_markdown(table):
    if not table:
        return ""
    # Assume first row is header
    header = table[0]
    rows = table[1:]
    # Create header
    md = "| " + " | ".join(str(cell) if cell else "" for cell in header) + " |\n"
    md += "| " + " | ".join("---" for _ in header) + " |\n"
    for row in rows:
        md += "| " + " | ".join(str(cell) if cell else "" for cell in row) + " |\n"
    return md

def df_to_markdown(df):
    if df.empty:
        return ""
    header = df.columns
    rows = df.values.tolist()
    md = "| " + " | ".join(str(h) for h in header) + " |\n"
    md += "| " + " | ".join("---" for _ in header) + " |\n"
    for row in rows:
        md += "| " + " | ".join(str(cell) for cell in row) + " |\n"
    return md

def markdown_to_docx(md_path, docx_path):
    try:
        pypandoc.convert_file(md_path, 'docx', outputfile=docx_path)
    except OSError:
        print("Pandoc not found. Downloading pandoc...")
        pypandoc.download_pandoc()
        pypandoc.convert_file(md_path, 'docx', outputfile=docx_path)

def main():
    #this is for table --  
    pdf_path = 'D:\ResAI\s40494-024-01167-8.pdf'
    # this is for resercgh parper pdf_path = 'CHH35-LungCancer.pdf'
    md_path = 'output.md'
    docx_path = 'output.docx'
    json_path = 'output.json'
    images_dir = 'images'

    # Create images directory
    os.makedirs(images_dir, exist_ok=True)

    # Convert PDF to Markdown and JSON
    json_content = pdf_to_markdown(pdf_path, md_path, images_dir)

    # Write JSON
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(json_content, f, indent=4)

    # Convert Markdown to DOCX
    markdown_to_docx(md_path, docx_path)

    print("Conversion complete. Check output.md, output.docx, and output.json")

if __name__ == "__main__":
    main()


