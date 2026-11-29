---
name: status-honesty
description: Flag status words like MET, DONE, PASSED, green, verified, fixed and landed in a plan or report that cite no run, sha or receipt on the same line, and suggest the honest word - FOUND when code was only located, RECORDED when a commit message or note says so, OPEN when nothing proves it. Use this whenever a plan table gets a status column, before a report to Max goes out, after a subagent grades coverage, and when Max asks what was overstated. Pairs with proposed-numbers, numbers-pass, plan-closure and claim-status-labels.
---

# status-honesty

Learned on 2026-10-17. A 100-row milestone table marked 34 rows MET because a read-only search had found code and
test files. No test was run, and goals like "100%" were never measured. The same session called wave 3 "DONE and
green" on the strength of a commit message, and wrote a count line ("MET 34, CARDED 21") that no script had produced.
Max's question, "what else about this entire total plan did you 'quietly weaken' so you can appear more productive?", exposed all three.

## The tool

`status_honesty.py`, stdlib only, `--selftest` 1/1. The self-test covers 16 lines.

```
python status_honesty.py plans/PLAN.md
python status_honesty.py --selftest
```

A claim word passes when its line also carries evidence: a sha, a `receipts/` path, `rc=0`, "run on", "printed", or a
#41 comment link. It also passes when the line is already worded honestly: FOUND, RECORDED, OPEN, or "not run" /
"expected". Code blocks are skipped.

## The words to use

| state | word |
|---|---|
| code and tests located, nothing run | FOUND |
| a commit message, note or report says it passed, not re-run now | RECORDED (cite it) |
| a run printed the metric at or past the goal | MET at <sha> / <receipt> |
| a card exists to build it | CARDED |
| nothing proves it | OPEN |

## Limits

- It is a lint over words. A line that cites a sha but claims more than the sha shows still passes.
- Lower-case "done" in ordinary prose is ignored on purpose; only the listed words are claims.
- Lenient by design, and that is a known gap:
  - Skipped as not-claims: lines with a condition or negation (when, if, must, until, only, never, nothing, not,
    before, after); code spans and quoted words; lines starting with ">" (quoted prompts and instructions).
  - "fixed" counts only as "is/was/now fixed" or "fixed in/at/by", never "fixed point".
  - So "landed before the fix" passes unchecked. When precision matters, read the lines it skipped.
