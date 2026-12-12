---
name: nightly-step-fate-census
description: Tallies each step in data/nightly/NIGHTLY_LOG.jsonl by exit code and sets it beside the entries in tv-forward/errata.md. Use this whenever a nightly step looks removable and you must first find why it exists.
---

# nightly-step-fate-census

1. Run `grep -o '"step": "[a-z-]*", "exit": [0-9]*' data/nightly/NIGHTLY_LOG.jsonl | sort | uniq -c | sort -rn` to see steps that died (nonzero exit) and survived (exit 0).
2. Run `grep -o "^- E[0-9]* \[[A-Z-]*\]" tv-forward/errata.md` to list errata ids and classes.
3. For each nonzero step, find the errata id that explains why it exists before suggesting removal. Count steps with no matching entry.
4. Check how many rows have dry_run true. Report counts only.

Born from: evo. Lens: Chesterton's fence. Parents: nightly-step-homes, failed-step-day-trace.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
