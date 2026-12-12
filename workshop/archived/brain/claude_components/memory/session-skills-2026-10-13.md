---
name: session-skills-2026-10-13
description: "24 skills built 2026-10-12/13 from the fast-pipeline session (race-lander, escape-proof, numbers-pass, tree-status, weak-assert-scan, ...), what each prevents, and the close-out state"
metadata:
  node_type: memory
  type: project
  originSessionId: f562dc10-7c7b-4c98-974e-28ac25ac02e7
  modified: 2026-10-14T01:23:54.306Z
---

Built in C:\Users\Max\.claude\skills (personal level; NOT yet mirrored into C:\Autotrade\.claude\skills):
momentum, race-lander (land.py), escape-proof (escape_check.py), second-source (compare_series.py), transcript-miner
(digest.py), scar-to-rule (scars.py), open-ledger-first (open_items.py), keys-in-process (run_with_keys.ps1),
survivor-court, live-only-edge, api-probe, interrupted-truth, guard-respect, handoff-pack, weak-assert-scan
(weak_asserts.py), call-time-collaborators (default_trap.py), numbers-pass (numbers_check.py), tree-status
(tree_status.py), mailbox-post (mailbox_post.py). Each script has tests; every planted bug was caught after fixes.

**Why:** each one turns a mistake that repeated this session into a mechanism (design rules v3's finding: a rule
without a mechanism does not survive). Measured fact behind escape-proof: in this Bash layer a doubled backslash is
halved, a single `\n` is not; I still hit the trap 3 more times while building these.

**How to apply:** land with race-lander when a peer is active; run numbers-pass before reports/commit messages with
counts; tree-status at start/end; mailbox-post for #41; keys-in-process when keys "are missing" before a restart.
The skill list shown to a session is trimmed by size: a missing skill can still be invoked by name.
Close-out state: SESSION_LEDGER_2026-10-11_fast-pipeline.md section 11 on root branch
`wip/fast-pipeline-closeout-2026-10-13` (not main; the work is parked on same-named branches, not landed). Related: [[screener-fast-pipeline-2026-10-11]],
[[cloud-claude-pack]], [[claude-mailbox]].
