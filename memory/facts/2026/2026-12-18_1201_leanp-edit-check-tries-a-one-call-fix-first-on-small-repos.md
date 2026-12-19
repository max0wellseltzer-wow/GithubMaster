---
type: facts
date: 2026-12-18T12:01:26Z
generated: { by: claude-code, at: 2026-12-18T12:01:26Z }
verified:
sources:
stale_after: 
replaces: memory/facts/2026/2026-12-18_1151_a-one-call-fix-sent-the-whole-small-repo-beats-a-lean-tool-s.md
---
# leanp --edit --check tries a one-call fix first on small repos

2026-12-18: when the check fails now and the repo's tracked files are under 60 KB, leanp --edit --check sends the whole repo in one tool-less call first and starts the tool session only if the check stays red (LEANP_ONESHOT=0 switches it off). 4 lace-4 bug-fix fixtures, haiku, 3 runs each: 12/12 right, $0.0013 and 6.3 s against $0.0018 and 9.9 s (-28%); explicit --oneshot $0.0012. The fallback never ran in the bench, so a miss is unpriced (at most 3 calls). Rows: workshop/research/2026-12-18_burst-control/bench/rows-oneshot-wide.jsonl; rerun: drive.py --arms auto,leanp,oneshot.
