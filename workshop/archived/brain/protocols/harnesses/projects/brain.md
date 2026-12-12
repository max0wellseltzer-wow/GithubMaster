---
name: Brain
purpose: projects
when: Map of the brain
source: C:/Autotrade/brain/CLAUDE.md
---
# The brain: what it can do, and the command for each

Max's charter: `_me/charter.md` (the third memory). Keep this map current and one screen long: `python -I -B brain/map_check.py` (MAP OK, else MISSING/EMPTY/LONG and exit 2).

## See
- Vital signs in one look: `powershell -File brain/pulse.ps1` prints the vital signs; `-Brief` or `python -B brain/pulse_brief.py` (the SessionStart hook) prints only what needs action.
- Now and next: `CONTEXT.md`. The business: `my-business/CONTEXT.md`, `my-business/work/`, `my-business/clients/`, `my-business/done/`.
- Which plan is for what: `../PLANS_IN_USE.md`; the build plan is `../plans/PLANactive.md`.
- Less-brain runs: `library/ablation/RESULTS.md`; under test: `ideas/2026-11-05_poking-the-brain/`; immune: `ideas/2026-11-05_the-immune-brain.md`.
- Nine child brains, `../brain_1/` to `../brain_9/`, each with its own charter, bred by `breed_brain.py`: `ideas/2026-11-05_bred-brains.md`.
- Who Max is: `_me/who-max-is.md`. Brain decisions: `_decisions.md`. Max's rulings: `../DECISIONS.md` (outranks every CLAUDE.md).

## Ask
- Ask: `python -I brain/ask.py WORDS...` gives file:line or NOT IN THE BRAIN (`-n N`, `--rebuild`); it reads Max's rulings (`_me/DECISIONS.md`) too.
- Read it like a brain: `connectome.py` (links, `--html`), `coactivation.py` (PC), `rhythm.py`, `recall.py WORDS`, `myelin.py`, `capture.py`, `dream.py` (`--write` to save); `ideas/2026-11-05_real-brains.md`.
- What the soup formed over the whole library: `structures/README.md`; rebuild with `python -I brain/structures/make_all.py` (`--quick`).
- Doubt the notes: `python -I -B brain/doubt.py` checks claims against the repo and names rulings DECISIONS.md lacks (`_doubt/`); `halflife.py` how long a fact lives; `reflex.py` + `reflexes.tsv`. Tests: `python -I -B brain/test_brain_uses.py`.
- Where Autotrade's mistakes pile up: `python -I -B brain/hotspots.py [N]` writes `library/research-2026-11-02/hotspots.tsv`.
- Research applied: `library/research-2026-11-02/APPLY.md`.
- Find a skill: `python -B brain/atlas/build.py` (the Skill Atlas page); `atlas/usage.py` counts use; `atlas/db_sync.py FILE.json` brings page notes back.
- Books and papers: `library/README.md`; `python -I brain/library/harvest.py` grows `library/catalog.jsonl` (from `library/topics.txt`); `python -I brain/library/fetch_texts.py` fetches free texts (not in git).

## Work on Autotrade with the brain alone
- What Autotrade is: `_me/autotrade.md`. How to land a change: `_me/landing.md`. The repo right now: `_me/autotrade-now.md`. Each project's rules: `_me/projects/`. Backups of the rules files: `_me/`; a live file that differs wins. Last full texts before the 2026-11-03 emptying: `_me/archive/startup_2026-11-03/`.
- Which version is which: `../VERSIONS.md` (every branch named, ATV-000 = main); `python tools/versions.py check`.
- Autotrade's own next step: the newest comments on issue #41 (`gh issue view 41 --comments`).

## Keep
- Back up the memory files: `powershell -File brain/snapshot.ps1` refreshes `_me/` and `_me/autotrade-now.md`, dates changed outside files into `_archive/` (log: `_the-move/move-log.md`), keeps `_me/mods/`, and runs `../protocols/harnesses/refresh.py`.
- Plant an idea: a dated file in `ideas/`; `python -I brain/index_notes.py` rewrites `ideas/INDEX.md` (`note_reads.json`). A 14-day RIPE seed: bud, cross, clone or compost (`ideas/2026-10-27_how-ideas-reproduce.md`), then `_lineage.md`.
- Cross a brain file with something from outside: one file in `hybrids/`; `python -I -B brain/hybrids/check.py` checks its shape.
- Cross two seeds or skills: `python skill-library/cross-breed/skill_soup.py A B` breeds every pair; `python skill-library/pollinator-routing/pollinate.py --top 5` picks pairs worth crossing.
- After a hand merge of an ordered record: `python skill-library/cross-cutting-check/cross_cutting.py FILE` finds a row citing a later id.
- Token lesson: a dated file in `savings/` (a lesson, not a rule; `savings/savings.md`).
- Hand off: `python brain/handoff.py new "TITLE"` writes the note (push state filled in); `Continues:` names the one it takes over. Read: `brief` (also `max`, `check`, `lint`, `lessons`, `chain`, `resume`, `close`, `measure`); the session-start hook prints `pulse`. Before going: `python plans/handoff.py preflight .`. Buttons: `copy_handoff.ps1`, `handoff_on_stop.ps1`.
- Sleep: `powershell -File brain/sleep.ps1 [-Replay [-Days N]] [-Print] [-SelfTest]`, or `python brain/sleep.py`, drafts `_sleep/REVIEW-*.md` (said twice, dead pointers, unread), changing nothing else; inputs `_sleep/sources.txt`, `_sleep/settled.tsv`.
- Run the stranger organs (`spore.py`, `benford.py`, `ephemera.py`, `lot.py`, `wax.py`, `testament.py`, `tune.py`, `genome_drift.py`): `python -I -B brain/test_organs.py`; roster `ideas/2026-11-05_stranger-organs.md`.
- Drill: a fresh agent with the brain alone answers seven tasks; verdict and gaps in `_drills/`.
- Harness copies of this file and the charter: `../protocols/harnesses/projects/`, kept in step by `../protocols/harnesses/refresh.py` (snapshot runs it).

## Not here
- Price data, API keys, Max's PC, MetaTrader, his live accounts and `~/Private`. Session transcripts live in `~/.claude/projects/`; `sleep.ps1 -Replay` and `atlas/usage.py` read them there.
- `_archive/`: dated copies, kept for good. `Planvibes/`: one saved cloud transcript (2026-10-29, the plan's order of work).
