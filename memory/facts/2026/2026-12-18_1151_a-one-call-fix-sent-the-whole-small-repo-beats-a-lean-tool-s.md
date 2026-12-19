---
type: facts
date: 2026-12-18T11:51:20Z
generated: { by: claude-code, at: 2026-12-18T11:51:20Z }
verified:
sources:
stale_after: 
---
# A one-call fix sent the whole small repo beats a lean tool session

2026-12-18, haiku, 4 bug-fix fixtures (workshop/research/2026-12-04_lace-4-driver-limits/fixtures), 3 runs each: leanp --oneshot with no file named (packs tracked text files to 60 KB, shows the failing check) was right 12/12, mean $0.0012 and 6.0 s; leanp --edit --check 12/12, $0.0018 and 9.9 s. Dearer (+17%) only on the fixture that needed a repair call. Use it for a fix in a repo under 60 KB with a check command. Rows: workshop/research/2026-12-18_burst-control/bench/rows-oneshot-wide.jsonl; rerun with drive.py --arms oneshot,leanp.
