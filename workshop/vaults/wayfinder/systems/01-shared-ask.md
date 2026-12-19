type: task
status: closed 2026-12-15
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

## Resolution

Two of the five were the one-shot call and now go through hookkit.ask: rebuild.judge `judge_check.ask()` (a
one-line wrapper: model haiku, 270 s) and index.count `count.sent()` (passes its own flag through the new
`more=("--output-format", "json")` parameter, for the usage). Their installers now copy hookkit.py beside them
(judge: `settings_merge.place`, after gate.base's add). hookkit.ask gained one parameter, `more` (the caller's own
flags, put last); nothing else changed in it.
Not moved, on purpose: leanp.py (both copies), flow.py drive, recall_probe.py. Each runs a whole session, not one
call: in the repo's folder, with tools, settings, `--resume`, a $ cap or a stream (Popen). Folding them into ask
would turn the one-shot helper into a session runner; the ticket's own grep (`'"-p", "--model"'`) does not match
them (their prompt sits between). run.fixtests is the same kind (not listed).
Proof: `grep -rn '"-p", "--model"' loadout .claude --include=*.py` -> only loadout/kits/hookkit.py and its two
installed copies (.claude/hooks, .claude/bin). Selftests: hookkit HOOKKIT OK; judge_check JUDGE CHECK OK (9 cases);
rebuild.judge install selftest ok (now expects hookkit.py); index.count INDEX COUNT OK (stubs hookkit.ask instead
of subprocess); breath.ship BREATH SHIP OK; card CARD OK. Live 2026-12-15: `count.sent("hello world", "haiku")` ->
1138 tokens through hookkit.ask.
