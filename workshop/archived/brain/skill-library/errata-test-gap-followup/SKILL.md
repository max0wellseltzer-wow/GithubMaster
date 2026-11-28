---
name: errata-test-gap-followup
description: Use this whenever tv-forward/errata.md gets an entry, because six lines hold five long entries and E5 is a test gap that the commit it blames may never have closed.
---

# errata-test-gap-followup

1. Run `grep -oE "E[0-9]+ \[[A-Z-]+\]" tv-forward/errata.md` to list each entry id with its class.
2. Run `grep -n "E5 \[TEST-GAP\]" tv-forward/errata.md | cut -c1-400` to print the E5 line, which names commit 729f6db and config/forward_gemini.toml. This directory is not a git repository, so do not call git.
3. Run `grep -rl "screener_configs" --include=*.py .` to list Python files that mention screener_configs, and check whether any test file is among them.
4. Report whether E5 looks closed. Do not edit the errata.

Born from: birth-by-use. Lens: . Parents: errata-entry-census, errata-open-age.

Status: Method judged by two blind Sonnet judges (useful 3, 2; fascinating 2, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.
