type: task
status: claimed by fa0985e4
blocked-by: none

## Question

Move every hand copy of the one-shot small-model call (rebuild.judge ask(), leanp.py, recall_probe.py, count.py, flow.py) onto hookkit.ask, so there is one

Done when: `grep -rn '"-p", "--model"' loadout .claude` finds the call only in loadout/kits/hookkit.py (and its
installed copies), each former copy imports hookkit.ask, and each piece's selftest passes. Where: rebuild.judge
judge_check.py ask() (the original, measured ~2,000 tokens fixed, 2 s), .claude/bin/leanp.py and
loadout/kits/limit/run/run.lean/leanp.py, loadout/kits/remember/compact/compact.probe/recall_probe.py,
loadout/kits/find/index/index.count/count.py, loadout/skills/flow/flow-blocks/flow.py. An installer that copies one
of these must now copy hookkit.py beside it (`place(KITS, repo, "hookkit.py")`). Keep each caller's own flags
(leanp needs tools; judge needs none): add parameters to hookkit.ask only where two callers need the same one.
Wave 1 (2026-12-13) made hookkit.ask; its selftest covers the stub and the missing-claude path.
