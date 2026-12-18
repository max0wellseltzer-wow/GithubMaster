<!-- ghm room doc-build: SKILL_DIR below means this folder, rooms/doc-build/ inside the ghm skill -->
# doc-build: Word, Excel, PowerPoint and PDF files that are right when opened

For "make me a spreadsheet / budget / invoice / report / slides / CV / letter as a file".

## Before making a file
1. Does it need to be a file? A table or text in the reply is cheaper; creating files "will use more of your
   limit" (Anthropic help). Make a file when the user will edit, print, send or reuse it.
2. Write the spec as a short list: sheets or sections or slides, each with its contents; who reads it; page or
   slide count. Ask only what changes the build.
3. If Claude's built-in docx/xlsx/pptx/pdf skills are on, follow them. Otherwise use the sandbox:
   `pip install openpyxl python-docx python-pptx` (PyPI is reachable on free plans), stdlib for CSV.

## Spreadsheets (xlsx)
- Totals, sums, averages, percentages and anything a user may change are **Excel formulas** (`=SUM(B2:B13)`), not
  numbers typed in. Inputs in their own clearly labelled cells; formulas point at them.
- Number formats on money (`£#,##0.00`), percent and dates; freeze the header row; widths fit the content.
- Check: reopen with openpyxl, list every formula cell, and recompute each total in Python from the inputs; they
  must agree. `python3 SKILL_DIR/scripts/check_xlsx.py file.xlsx` prints formula count, hard-coded totals and
  #REF!/#DIV/0! risks.

## Documents and slides (docx, pptx)
- Real headings (Heading 1/2 styles), not bold lines; lists as lists; tables as tables.
- No placeholder text left ("Lorem", "[Name]", "TBD", "XX"). Dates and numbers match what the user said.
- Slides: one idea per slide, at most 6 bullets of at most 10 words; speaker notes for detail.
- Check: reopen the file, count headings, paragraphs, tables or slides, and grep the text for placeholders.

## Reply after making it
- Give the download link, then at most 5 lines: what is in it, the checks that ran and their result. Never paste
  the whole document back into the chat; it would be re-sent with every later message.
- Changes later: edit the same file with a script that changes only the named parts, then re-run the checks.
