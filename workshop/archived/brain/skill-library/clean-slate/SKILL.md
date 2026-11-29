---
name: clean-slate
description: Masks every word of the current solution inside a requirement and reports the solution-contamination ratio and the restated requirement. Use this whenever Max writes a requirement that already names its own implementation. Pairs with view-from-zero, beginners-eye, read-as-spec and pov-core.
---

# clean-slate

An OBLITERATE lens of the point-of-view family (engine: pov-core). A requirement written after the solution exists tends to describe the solution. This lens blanks every solution word with `[_]` and measures how much of each sentence was solution. What survives is the need itself. Sentences with no solution words are counted as pure need.

## The tool (ships with this skill)

```
python clean_slate.py --selftest
python clean_slate.py <requirement.txt|text> [--opt solution=impl.py] [--json]
```
```python
from clean_slate import apply
v = apply(req_text, solution="C:/path/impl.py"); v["stats"]["contamination"], v["findings"][0]["what"]
```
With `solution=` (a file or text), the solution vocabulary is every identifier in it plus its snake/camel parts. Without it, solution-shaped tokens in the text itself are masked: backticks, snake_case, CamelCase, file.ext, paths and ACRONYMS.

Example: `[clean-slate] (text) 3% of the requirement's content words belong to the current solution; 6 of 7 sentences are pure need`

## Uses and limits

- Matching is exact on words and identifier parts, so "caching" does not match `cache`. Plain-English names of the solution can slip through.
- Common words used in the solution (get, run, data) are masked too when a solution file is given. Read the restated text, not just the ratio.
