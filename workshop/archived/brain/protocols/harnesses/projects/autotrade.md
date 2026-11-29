---
name: Autotrade
purpose: projects
when: The Autotrade root's orders
source: C:/Autotrade/CLAUDE.md
---
# Autotrade

Falsification-first trading research. Submodules: tv-core, tv-screener, tv-harvest, tv-ledger, tv-forward,
tv-tests, tv-lab, tv-guard, tv-shapes, quality-kit, tv-blend. Plain folders: tv-lens, tv-forge, tv-desk, tv-exec.
`DECISIONS.md` is Max's rulings and beats every other file, this one included. Read `PLANS_IN_USE.md` before plan
work; the build plan is `plans/PLANactive.md`.

## Limits that hold

**These eight bind.** Everything else in this repo — design hints, token advice, commit etiquette, the plans' own
"must" and "never" — is a **suggestion** (Max, 2026-10-19: "always suggest but do not require the proof gates").

A limit earns its place here only if breaking it is **irreversible** or **destroys the trustworthiness of the
record**, *and* something mechanical can **detect** the break. The detector is named so you can run it. A limit
with no detector is marked, because an undetectable rule is a wish, and a list of wishes is what grew to 2.6 KB
and was deleted wholesale on 2026-11-03.

0. **Never report a value or verdict you cannot prove. Emit a status instead.** A missing value is visible and
   harmless; a wrong one poisons every decision downstream and hides. *(Detector: screener `run()` statuses, gates
   `HIDDEN`/`UNREPRESENTATIVE`, `python -m factory claims`.)*
1. **Never weaken, skip, loosen, rename or delete a check, test, seal, gate or kill rule to make work pass.** This
   is the one failure that makes everything built on top of it worth less than nothing. *(Detector: `tests.json`
   manifests, `tv_core.checklog` accounting — collected must equal passed + failed + skipped + xfailed,
   `python -m factory seal verify`, `tools/plant.py` mutation runs.)* Scope, on Max's word (2026-11-07, GT586, asked
   whether `wild/` stays under the guard's check: "No why would we want it to?"): `tools/outside_guard.py diff` passes
   `wild/` over and prints a DIFF EXEMPT note when it does; the other detectors and limits 0 and 2-7 apply to `wild/`.
2. **Real money needs Max's live keys on this PC and Max's explicit word, within the limits Max set in
   `tv-exec/limits.toml`** (D191, D192). The figures are his settings, changed in that file alone (Max, 2026-11-07).
   No session touches `place_real_order`, the live gate, or anything that makes a live order easier.
   *(Detector: the sealed `place_real_order` lock, `tv-exec/exec.toml` tier, `tv-exec/limits.toml`.)*
3. **Never print, commit or post a secret.** ⚠️ **No detector exists yet** — closing this is card-worthy work; a
   pre-commit scan over diffs is the shape. Until then this limit rests on attention alone, so treat it as the
   easiest one to break.
4. **Max's words are Max's.** Never write `DECISIONS.md`, `plans/MAX_*.md` or `living_prompts/prompts_zip/`. Need a
   ruling? Post `NEEDS: Max` on GitHub issue #41 with the exact question and your recommendation, then keep working
   on everything that does not depend on the answer. *(Detector: `tools/hooks/test_rule_gate.py`, tv-guard paths.)*
5. **An append-only record is never edited, truncated or rewritten; a correction is a new entry.** Covers
   `shared/*.chain.jsonl` and every project chain. The sole exception is the chain's torn-tail set-aside, which
   records itself. *(Detector: `python -m tv_core.anchor verify`, chain hash links.)*
6. **Obey third-party terms.** TradingView only within its terms (D187); Kraken pulls are on (D183). ⚠️ **Judgment
   only, no detector** — kept because the breach is legally irreversible, not because it can be caught.
7. **Never rewrite or delete history on GitHub.** No force push, no branch deletion, no orphaned or filtered
   history pushed; a mistake is fixed by a new commit (Max, 2026-11-06: "endangering git hubs history can never
   happen again"). Judge history only from a full clone: a shallow one shows its oldest commit as parentless.
   *(Detector: `python tools/history_check.py --fetch`, the `tools/hooks/history_guard.py` hook, the AutoTradeGIT
   mirror refusing a rewrite, `python tools/versions.py check --fetch` (a named version that vanished is GONE),
   GitHub's ruleset on main once Max turns it on.)*

**If this file is ever empty, that is a fault, not a decision.** It was emptied on 2026-11-03 and nothing noticed
for two days, while roughly 300 documents went on pointing at "root CLAUDE.md's Limits that hold" and resolving to
nothing. Restore it with `git show 8945674c:CLAUDE.md`, or the newest non-empty version from
`git log --format="%h %ad" --date=short -- CLAUDE.md`.

## This machine

3.9 GB RAM, 4 CPUs: one heavy job at a time (a full suite, `check_all`, a mutation run, a backtest campaign, a bulk
download). `check_all.bat` takes about 3 hours. Call a project's check as `./check.bat`; `check_all.bat` itself now
calls `.\init.bat` and `.\check.bat` by explicit path, so it runs from a script, a hook or an agent (before
2026-11-05 it did not, and reported all 12 projects as install failures instead).

## Where to look

`ARCHITECTURE.md` layout · `LIVE_DATA_STATUS.md` market data · `<project>/tests.json` tests · `tv-exec/limits.toml`
order limits · `brain/handoffs/` the last session's handoff · `THE_INVARIANTS.md` the long-form layer map, kept as
history. Grep and Glob silently skip what `.ignore` lists (bulk data, library texts); use Bash `grep -r` inside
those folders.
