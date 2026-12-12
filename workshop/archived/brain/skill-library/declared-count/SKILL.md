---
name: declared-count
description: Make every parser or reader reproduce a declared record count or halt - read `EXPECTED_<NAME>:<n>` from a file header (or take n as an argument), count what was actually parsed (regex matches, JSONL rows, CSV rows, pipe-table rows, non-blank lines), and raise DeclaredCountError with both numbers on any mismatch; a @declared decorator wraps any parse function. Use this whenever Max writes or changes a parser, loader, extractor or file reader, ingests a list whose size is known ("247 dials", "500 tickers", "38 rows in Table 2"), asks "did it read everything?", or a pipeline may be silently dropping or duplicating records. Pairs with schema-contract, data-intake, data-hygiene, conserve-check and textbook-handshake.
---

# declared-count

From Max's math work: "EXPECTED_DIALS: 247 - any parser MUST reproduce this count or halt." A parser that drops one record in a thousand looks fine on every spot check. Declaring the count in the data (or at the call) turns a silent drop, a duplicated row or a regex that misses a variant into an immediate, loud halt with both numbers.

## The tool (ships with this skill)

`declared_count.py` - pure stdlib, selftest 9/9:

```
from declared_count import verify_file, count_regex, count_jsonl, declared, DeclaredCountError
verify_file("dials.txt", count_regex(r"^DIAL "))        # header line: "# EXPECTED_DIALS: 247"
@declared(name="DIALS")                                  # count = len(result); source = first arg
def parse(path): ...
@declared(expect=500, count=lambda df: len(df["rows"]))
python declared_count.py data.jsonl --jsonl              # or --regex PAT / --csv / --table / --lines, --expect N
python declared_count.py --selftest
```

- Declaration line: `EXPECTED_<NAME>: <n>` within the first 50 lines, optional comment prefix (`#`, `//`, `;`, `%`, `--`). Several names need `name=`; none is an error.
- Counters never count the declaration line itself; `count_jsonl` raises on a corrupt row rather than skipping it.
- Error message: `EXPECTED_DIALS: declared 247, counted 246 (-1) in parse - halting`; `.declared` / `.actual` on the exception.

## Uses and limits

Put the declaration in the source file when you control it (or in the call when it comes from a paper/table caption), and wrap the parse function once. Limits: a matching count does not prove the right records were read (pair with schema-contract for content); the declaration itself can be wrong - when the halt fires, check both sides before "fixing" the parser to match.
