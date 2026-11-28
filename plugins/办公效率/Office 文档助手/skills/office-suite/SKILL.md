---
name: office-suite
description: Create local Word DOCX reports, Excel XLSX workbooks and PowerPoint PPTX decks, read their contents, or edit spreadsheet cells into a new file. Use when the deliverable is an Office file.
---

# Office 文档助手

Use the plugin's create_word, create_excel, edit_excel, create_powerpoint and read_office MCP tools. File paths must be absolute local paths. Outputs must have a new filename and an existing parent directory. Source files are preserved.

- Word: provide title, paragraphs and optional tables as arrays of rows/cells.
- Excel: provide a mapping of sheet names to row arrays. Formula strings beginning with "=" are stored. This engine does not calculate formulas or provide verified cached results; say so when formulas are used.
- PPT: provide slides with title and bullets. This creates a basic editable deck. Do not promise a finished visual design or pixel-perfect rendering.
- read_office reports truncation; increase max_rows only when the complete requested content is needed.
- Old .doc/.xls/.ppt formats, macros, Office rendering and complex layout preservation are outside this plugin's scope. Do not rename extensions to claim a conversion.
- Inspect the generated file by reading it back before reporting success. Only call a file "visually checked" if a separate viewer was actually used.

Without MCP, resolve the plugin root two directories above this skill and run:
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "<plugin-root>/scripts/run.ps1" --request "<absolute-request.json>"
The request is {"tool":"create_word","arguments":{"output":"C:/.../report.docx","title":"周报","paragraphs":["本周进展"]}}.

The launcher automatically prepares Python 3.12 and locked dependencies on Windows x64. First launch needs internet. Customer settings live outside plugin code in %LOCALAPPDATA%/CodexApiPlugins/config/office-suite.json; allowedRoot optionally limits file access. Report real startup errors and the log path under %LOCALAPPDATA%/CodexApiPlugins/logs/office-suite/.
