---
name: literal-docstring-crucible
description: Takes the opening lines of canary.py and dsl.py literally and greps for code that would make them false. Use this whenever a missed canary detection or a screen's JSON safety is cited as settled.
---

# literal-docstring-crucible

1. Claim one, from tv-lens/lens/scan/dsl.py, is "JSON, never evaluated as code". Run `grep -HnE '(^|[^.a-zA-Z_])(eval|exec|compile|getattr|globals|__import__)\(' tv-lens/lens/scan/dsl.py`.
2. Claim two, from tv-screener/screener/intraday/canary.py, is "through the same code". Run `grep -HnE '^\s*(el)?if .*(canary|planted)' tv-screener/screener/intraday/canary.py`.
3. Keep a claim on no hits, restrict it if hits only touch planting, and discard it if input reaches evaluation or detection branches.
4. Grade S0-S3 per harnesses/audit/crucible.md. A null result is a full success.

Born from: crucible. Parents: exaptation-finder, priming-detector.

Status: Read and kept by a living Claude (useful 2, fascinating 1): tests a safety claim in dsl.py against the code and it held; Crucible does real work here, though the canary half is weak. Commands checked, status PASS. Not yet shown to help on a real task.
