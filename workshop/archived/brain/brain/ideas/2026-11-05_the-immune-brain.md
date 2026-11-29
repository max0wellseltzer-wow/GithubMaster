# The immune brain: three organs that doubt, age and flinch (2026-11-05, cloud session, experimental)

Max: "use the brain folders ... as a source of inspiration and then build something even cooler." Everything here ran on the
real brain in this session, and every number below comes from those runs; the receipt files are named at the end.

## Why these three
The brain could store (`ideas/`, `library/`), consolidate (sleep), back itself up (snapshot) and show its vital signs (pulse). It
could not tell when it was wrong, it had no sense of how fast its own facts go stale, and nothing in it helped an agent while the
agent was working. The breeder brief (`../../briefs/1J_brain_breeder.txt`) asks for exactly that: ways to forget or shrink, ways
to be useful mid-task, a way to notice being wrong, and nothing that needs Max. The research the brain gathered
(`../library/research-2026-11-02/brain-memory.md`) adds three findings: old-versus-new fact conflict is the weakest skill of every
memory system tested; the burden of proof sits on every line a session loads; traces need evaporation or they become noise.
An immune system does all three: it tells self from wrong, it ages, and it reacts without being asked.

## 1. Doubt (`../doubt.py`): the brain checks what its own notes claim
Sleep asks what is said twice and what points nowhere. Doubt asks whether what is said is still true. It reads the live notes
(the L1 and L2 files `_sleep/sources.txt` names, minus history files), pulls out every claim a script can test, and tests it
against the repo as it is now: a path exists, a commit is in the history, a D-number has a row in DECISIONS.md, a GT id is a card,
a count ("22 notes") recounts, the RESTART a note calls newest is the newest, a date a note expected something by has passed, a
living prompt's status line matches the README. Each claim HOLDS, is WRONG, is DUE, or CANNOT be told here (a path on Max's PC,
a submodule not checked out, a proposal rather than a fact). It edits nothing. It writes a CHECK file (like sleep's REVIEW), the
whole result in `_doubt/latest.tsv`, one row per run in `_doubt/checks.tsv`, and an append-only `_doubt/wrong.tsv` of WRONG,
HEALED and DUE events: the brain's record of being wrong and of getting better. A "no" in `_doubt/settled.tsv` (not yet there: a
session creates it the first time it says no) is not asked again.

First run on the real brain (14:39): 10,323 claims in 171 live notes; 3,154 hold, 87 wrong, 0 due, 7,082 cannot be told here
(3,160 of those are paths on Max's PC, checkable there). In the core a session starts from (L1 files, CONTEXT.md, the map,
`_me/`) it found three wrong claims, all real and all found by hand earlier in the session before doubt existed:
- `_me/autotrade.md:26` and `_me/landing.md:23` still point at `.claude/skills/...`; the skills moved to `skill-library/` on
  2026-10-30 (commit 03a3a846), so the brain's own restart copy would send a fresh session to the wrong place.
- `CONTEXT.md:27` names a handoff that was moved to `handoffs/archive/` on 11-03.
It also found the ideas index saying "22 notes" where there were 35. `index_notes.py` was rerun; the second check (14:41) shows
that claim HEALED, which is the loop working: doubt finds, a session fixes, the next check records the healing. The second check
also caught this note's own map line before the note existed. Cost: about 6 seconds, standard library, no model call.
Limits: a count is checked only where a recipe exists; a hex word is a commit only on a line about commits; a hedged line ("for
example", "no longer") is a proposal, not a claim; the cloud cannot see the PC, so 7,082 claims wait for a run there.

## 2. Half-life (`../halflife.py`): how long a fact lives, measured from git instead of guessed
A fact with no half-life written down is treated as eternal, which is how stale numbers get trusted (AGENT_WAVES.md, C3). This
replays the history of every live note (renames followed, merges shown against the main line), takes every fact-like line that
ever existed (8+ words, not a heading) and records when it was born and when it was changed or removed. A line still present is
censored, not dead, so a Kaplan-Meier estimate gives each file its half-life, the age at which half of its lines have changed,
and the brain its own. Then it names the live lines older than their file's half-life: facts that outlived most of their
siblings and that nobody re-checked.

Measured today: the brain's half-life is 16.0 days over 14,225 facts (1,167 changed; a quarter changed by 8.9 days). Nine
files have changed enough to carry their own: `savings/2026-11-02_permanent-setup.md` under 0.1 d, `library/INDEX.md` 2.3 d,
the root `CLAUDE.md` 3.3 d (200 facts ever, all 200 changed: Max archived the session-start context on 11-03), `brain/CLAUDE.md`
4.8 d, `LIVE_DATA_STATUS.md` 7.7 d, `tv-desk/CLAUDE.md` 8.2 d, `tv-lens/CLAUDE.md` 8.8 d, `tv-forge/CLAUDE.md` 8.9 d,
`plans/RULES_CARD.md` 15.9 d. The other 162 live notes have not changed enough to measure. 209 live lines are older than their
file's half-life; the oldest are LP-001's header lines at 25 days, which is right: a living prompt's parents do not change.
Sleep calls a file STILL after 30 days (a proposed number); the measured half-life is the number to set it from.

With `--gists` it also writes `_cold/GISTS.md`: for every cold seed in `ideas/` (ripe by git age and never opened in the last
read count) a title, the note's first fact and a pointer, so a session reads the gists first and a note only when its gist earns
it. That is the shrink the brief asks for, done the way the research says a summary should be done: a gist with a pointer,
never a replacement, and nothing moved. Today nothing is cold at 14 days, because the brain is nine days old; the first seeds
ripen on 2026-11-10. At a 7-day horizon (`--ripe 7`) two of 35 notes are already cold.
Limits: a line rewritten for wording counts as a change; generated registers (the soup, the slop mining) inflate "alive"; the
cloud's history is a shallow clone deepened back to the brain's birth on 10-27.

## 3. Reflexes (`../reflexes.tsv`, `../reflex.py`): scars that fire while an agent works
The brain is a library nobody consults under pressure. A reflex needs no consulting. Each row of `reflexes.tsv` is a trigger
(a regular expression), where it looks (a Bash command, a file path, a Read, a Glob, a Grep), the warning in one line, and the
scar it comes from. 24 were seeded from scars the brain already recorded: check_all takes 3 hours, never `git add -A` at the
root, `python -I` cannot import MetaTrader5, `claude -p "/usage"` is a paid prompt without `MSYS_NO_PATHCONV=1`, PRN is the
Windows printer, Yahoo `range=max` returns quarterly bars, `tv-exec/limits.toml` is real money, DECISIONS.md is read by
D-number and never whole, never Glob the workspace root, never wait on a background job inside a reply, and so on; each row cites
its file and line. `reflex.py hook` reads a Claude Code PreToolUse event and answers with the matching warnings as
`additionalContext`, which the model reads next to the tool result. It never blocks (proof gates suggest, never require) and it
prints nothing when nothing matches, which is almost always, so a session pays nothing for the reflexes it does not need; the
same reflex stays quiet for 30 minutes after firing in the same session. Measured here: 39 ms per call on a command that matches
nothing. Every fire is one line in `_reflex/fired.tsv` (not yet there: no hook has fired), and that is how a reflex earns its
rent: `rent` shows which fired in 30 and 90 days, `retire` moves one silent for three 30-day windows to `_reflex/retired.tsv`
(not yet there either; apoptosis: a sustained silence, not one quiet week), and `learn` proposes rows for scars that have no
reflex yet.

The hook is not installed: a hook changes every session, so it is Max's to add (D201: only hooks that pay). The line, for the
project `.claude/settings.json` or the PC settings, under PreToolUse with matcher `Bash|Write|Edit|MultiEdit|Read|Glob|Grep`:
`python -S -B C:/Autotrade/brain/reflex.py hook` (timeout 5). After a week, `python -I -B brain/reflex.py rent` says whether
it paid.

## How this maps to the breeder brief
- Forget or shrink: the gists (read two lines, not a note), reflex retirement, and doubt's settled list.
- Useful mid-task: the reflex hook; `doubt.py --print` before trusting a note's numbers.
- Notice it is wrong without a human: doubt's WRONG and DUE, the half-life's "older than its siblings" list.
- Nothing from Max: snapshot now runs doubt, sleep now runs the half-life and the gists; only the hook line waits for him.

## How we will know whether it worked (said now, before it is known)
- Doubt: over the next month `checks.tsv` should show the core at 0 wrong and `wrong.tsv` showing HEALED rows; a stale pointer
  that bites a session should be one doubt had already listed. If after a month the wrong list is noise nobody settles, doubt is
  a landfill of its own and gets cut to the core files.
- Half-life: if `_me/` turns out to change weekly, snapshot should run more often; if the idea notes never change, the gists
  shrink what a session reads by 11-10. If the measured half-life does not move what anyone does, it is a number, not an organ.
- Reflexes: `rent` after 30 days. A reflex that fired and whose warning changed the next command earned its place; one that never
  fired in 90 days goes. If every fire is noise, the table shrinks until the rest pay.

## Not built, on purpose
No model call anywhere: a judge that is a script can be checked, one that is a model cannot (the soup's lesson, D203 draft).
Doubt edits no note. The ablation question in `../library/research-2026-11-02/APPLY.md` (does the folder help at all) is untouched.

## Receipts
`_doubt/CHECK-2026-11-05-1439.md` and the checks after it, `_doubt/checks.tsv`, `_doubt/wrong.tsv`, `_doubt/latest.tsv`,
`_doubt/halflife.tsv`, `_cold/GISTS.md`. Each organ carries its own selftest in a throwaway repo: `python -I -B brain/doubt.py
--selftest`, `brain/halflife.py --selftest`, `brain/reflex.py --selftest`. Pulse gained DOUBT, HALFLIFE and REFLEX lines; the
session-start brief speaks only when the core holds a wrong claim or a date came due. Skills that fed this, by name:
brain-context-claim-check (a method that was never run), leitner-recheck, half-life, immune-memory, stigmergy, apoptosis,
scar-to-rule, memory-prune and sleep.py's own source rules.
