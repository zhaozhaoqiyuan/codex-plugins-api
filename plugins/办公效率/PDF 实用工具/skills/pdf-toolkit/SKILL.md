---
name: pdf-toolkit
description: Extract text from local PDF files, merge PDFs, export selected pages, render a page to PNG, or create a PDF from Chinese and Latin text. Use for local PDF operations.
---

# PDF 实用工具

Use pdf_info, pdf_extract, pdf_merge, pdf_split, pdf_render and pdf_create from this plugin. Input/output paths must be absolute and local. Outputs always require a new filename and an existing parent directory.

- Pages are 1-based. pdf_split accepts page numbers in the requested order.
- pdf_extract reports truncation and next_page. A truncated page requires re-reading that page with a higher max_chars; do not present partial text as complete.
- Text extraction has no OCR. An empty scanned page is not an empty source document.
- Encrypted PDFs are unsupported; ask for a decrypted copy.
- pdf_render renders one page with PDFium and returns the PNG path, width and height. Read the image with an available image viewer before claiming visual verification.
- pdf_create makes a text PDF with a Chinese CID font. It does not reproduce an existing document's layout.
- Inputs are limited to 100 MiB and 2000 PDF pages; merged outputs also have at most 2000 pages.
- After writing a PDF, read its page count or text to verify the requested result. Merging/splitting may invalidate existing digital signatures; do not claim signatures were preserved.

For CLI fallback, run the plugin's scripts/run.ps1 with --request and an absolute JSON request file:
{"tool":"pdf_split","arguments":{"path":"C:/.../source.pdf","pages":[1,3],"output":"C:/.../selected.pdf"}}.

The launcher prepares locked local dependencies on Windows x64. First use requires internet. Settings are preserved outside plugin code at %LOCALAPPDATA%/CodexApiPlugins/config/pdf-toolkit.json; allowedRoot can limit file access. Startup logs are under %LOCALAPPDATA%/CodexApiPlugins/logs/pdf-toolkit/.
