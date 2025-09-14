# TODO: Advanced DOCX Conversion Enhancements

- [ ] Integrate python-docx to replace pypandoc for DOCX conversion
- [ ] Implement explicit DOCX page breaks to preserve PDF page structure
- [ ] Detect LaTeX/math formulas in markdown and convert to embedded images or Office MathML
- [ ] Improve text styling and layout fidelity in DOCX output
- [ ] Test enhanced DOCX conversion on sample PDFs with complex layouts and formulas
- [ ] Handle errors and edge cases in new conversion pipeline

# TODO: Improve PDF Table Extraction

- [x] Add import for camelot library
- [x] Modify table extraction logic to prioritize camelot over pdfplumber
- [x] Enhance table_to_markdown function to auto-detect headers
- [x] Improve handling of empty cells and inconsistent row lengths
- [x] Add comprehensive error handling for table extraction
- [x] Test the improved table extraction on sample PDFs
