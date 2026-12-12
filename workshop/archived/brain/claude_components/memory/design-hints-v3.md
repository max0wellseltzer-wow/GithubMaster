---
name: design-hints-v3
description: "D180 (2026-10-21): DESIGN_HINTS_v3_2026-10-12.md are HINTS, never enforced (were rules under D158); every rule names its mechanism; section D = how to work with Max; escape-proof hook installed"
metadata:
  node_type: memory
  type: project
  originSessionId: f562dc10-7c7b-4c98-974e-28ac25ac02e7
  modified: 2026-10-15T23:26:27.659Z
---

Max answered "yes to all descisions" (MAX_PROMPTS_2026-10-13.md P8) to the fast-pipeline close-out list. Recorded as
D158 on root main (1b076a7). C:\Autotrade\DESIGN_HINTS_v3_2026-10-12.md (renamed from DESIGN_RULES; D180 made them hints, never
enforced: a hint only fills a gap, after asking Max). Shape: A truth (run it or label it, verified = matched against the reference, distrust data,
baseline/luck/costs, pre-register, fresh-eyes review), B safety (no money, secrets never in text, private files,
never route around a guard), C craft (red first, register every test, the pen, landing order, fit the machine, no
backslashes through the shell, errata, call-time collaborators), D working with Max (do don't narrate, never stop with
queue non-empty, never re-ask settled, do the request at its size, report open items in full, instructions that work
on his machine, keep the thread).

**Why:** v2 rules without mechanisms failed repeatedly in practice; v3 ties each rule to a tool/test/hook and an incident.
**How to apply:** read v3 at session start in C:\Autotrade. The escape-proof PreToolUse hook (matcher Bash) is installed
in C:\Users\Max\.claude\settings.json: write backslash-carrying text with Write/Edit, not heredocs or python -c.
Still with Max: rotate the Alpaca secret; give the HARVEST_CONTACT value. Supersedes [[design-rules-v2]].

**D161 (landed 2026-10-15, root 3e1ea88; Max: "I do not need a single one right now"):** retired as RULES (tools stay):
STATE_PACKET/OPEN_TASKS_LEDGER at session start (start = #41 + the RESTART or ledger the task names + DECISIONS tail),
state_packet/closure after landing, wiring-map loop law, code-cage mandatory, all :20-:58 run windows (lens/forge code
still gates: pass --no-gate), check_all per tv-core change (check.bat where used; check_all only for contract changes),
"stop and ask" priority items, per-project job counts (C5 is the one number), D46/D9/D30, shared-block ceremonies,
append-only for errata.md/progress.txt (DECISIONS + chains stay append-only; DECISIONS edited only on Max's specific
command). D162-D164 = plan rule verdicts, instance cycling, fleet writer keys. Next free decision D166.
Other sessions claim the pen mid-check: the tv-lens/tv-forge chain guards then error at teardown; hold the pen during
checks. check_all measured 2 h 56 min (tv-forge 1 h 49 min). See [[take-max-literally]].

**2026-10-21 (D180):** Max made all design rules DESIGN HINTS. Never cite one as a reason to refuse or delay; use one only to fill a gap Max has not covered, and ask him first.
