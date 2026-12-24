type: prototype
status: closed 2026-12-15
blocked-by: 03

## Question

Turn the weekly sweep's cards into lessons: code groups repeated Lessons lines across cards; hookkit.ask names each group; the top ones are proposed to Max

After 03: code groups the `## Lessons` lines of all cards by shared words; hookkit.ask names each group in one line;
groups seen in 5+ sessions are proposed to Max as a rule or a fix ticket. 192 cards exist (2026-11-16 to 12-05).

## Resolution

Extended the sweep's own `workshop/vaults/sessions/collect.py` (no new piece): `collect.py --lessons` reads every
card's `## Lessons` lines, groups them by code (greedy: the content-word pair found in the most sessions' lessons
takes every lesson holding both words; repeat while a pair is in 3+ sessions), names each group in one line with
hookkit.ask (haiku; `rule: <name>` or `fix: <name>`; no model: the shared words stand as the name), and writes
`workshop/vaults/sessions/LESSONS.md`: groups in 5+ sessions listed as proposals for Max (a rule or a fix ticket),
every group with its lines and card links below. Nothing is applied. SWEEP.md step 6 runs it weekly; the sessions
README lists LESSONS.md. card.py (03) already writes each card's Lessons; nothing of it was copied.
Proof: `python -B workshop/vaults/sessions/collect.py --selftest` -> `collect selftest ok` (made-up cards, ask stubbed
with GHM_ASK_STUB: 5-session group proposed as a fix ticket, 3-session group listed only, lone lesson left out, no-model
name). Live 2026-12-15, real haiku, 34 s: `python -B workshop/vaults/sessions/collect.py --lessons` -> 203 Lessons
lines on 193 cards; 16 groups; 10 proposals. Top: stop hooks (19 sessions, rule: verify and report, do not force git
changes to quiet them), check master before redoing work (8), stage files by name, `git add -A` is denied (7), check
the working folder and full paths (7), merge master early (7), auto mode blocks commits (6), usage limit hit (6),
give whole runnable steps (6); fix tickets: permission gates block commits/PRs/pushes (5), sessions stall on push
grants, hook edits, unreachable PC files (5).
Open: the proposals wait on Max; group names come from haiku and change a little per run.
