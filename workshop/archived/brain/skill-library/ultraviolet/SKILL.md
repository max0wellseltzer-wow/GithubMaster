---
name: ultraviolet
description: Finds marks invisible in normal reading (zero-width characters, homoglyph letters inside Latin words, non-breaking spaces, trailing whitespace, mixed line endings, tab and space mixes) with line and column. Use this whenever Max pastes text or a file that behaves oddly or before landing text another tool will parse. Pairs with data-hygiene, windows-gotchas, x-ray and pov-core.
---

# ultraviolet

A SENSE lens of the point-of-view family (engine: pov-core). It shows marks that the eye cannot see but that parsers, diffs and string compares do see. It reports zero-width and bidi control characters, non-breaking and other exotic spaces, Cyrillic, Greek or fullwidth letters hiding inside Latin words, trailing whitespace, CRLF/LF/CR mixes, and indents that mix tabs and spaces. Each finding carries its line and column.

## The tool (ships with this skill)

```
python ultraviolet.py --selftest
python ultraviolet.py <file|text> [--json]
```
```python
from ultraviolet import apply
apply("C:/path/config.md")["stats"]   # marks, zero_width, homoglyph, trailing, line_endings{CRLF,LF,CR}, ...
```
Example: `[ultraviolet] (text) 4 invisible mark(s): zero-width 1, homoglyph 1, trailing 1 + mixed line endings`

## Uses and limits

- Files are read raw (`newline=""`), so line endings survive. Text passed on the command line has already lost its CRs.
- A homoglyph is flagged only when a non-Latin look-alike sits in a word that also has ASCII letters. Whole words in Russian or Greek are not flagged.
- The lens does not fix anything. It only shows the marks. It does not read structured data (items or series).
