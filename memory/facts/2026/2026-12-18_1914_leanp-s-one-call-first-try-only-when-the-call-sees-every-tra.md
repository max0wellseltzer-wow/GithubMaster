---
type: facts
date: 2026-12-18T19:14:11Z
generated: { by: claude-code, at: 2026-12-18T19:14:11Z }
verified:
sources:
stale_after: 
replaces: memory/facts/2026/2026-12-18_1201_leanp-edit-check-tries-a-one-call-fix-first-on-small-repos.md
---
# leanp's one-call first try: only when the call sees every tracked file

2026-12-18: leanp --edit --check tries one tool-less call first when the check fails now and small() holds: every tracked file is text and all fit in 60 KB (LEANP_ONESHOT=0 switches it off). 4 lace-4 fixtures, haiku, 3 runs: 12/12 right, $0.0012 against the session's $0.0018. Why seen-whole: with the cause inside a .gz (bench/missfix.py) the blind try cost $0.0049 against $0.0021 and 2 of 3 passed by a workaround; not routed, $0.0019 and the real fix 3/3. HINT (the check's output may stop at the first failure) cut the two-bug fixture's repair calls from 6 of 6 to 1 of 6. Rows: workshop/research/2026-12-18_burst-control/bench/rows-auto-final.jsonl, rows-miss-before.jsonl. Lesson: a default measured only where it wins is not measured; price its miss before shipping.
