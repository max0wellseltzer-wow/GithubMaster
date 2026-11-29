---
name: Algo Lab
purpose: projects
when: The algo-lab project's orders
source: C:/Autotrade/ideas/algo-lab-complete-v15/algo-lab/CLAUDE.md
---
# Algorithm Evolution Lab — project instructions

Python package `algo_lab` (seed of the full `algo_evolution` build in `docs/spec/`).
Backtest and shadow only: no order endpoints, no broker connections, ever, in this build.

## Machine and owner

- Windows 10, 64-bit Python 3.13, **4 GB RAM**, older i5. Default to one worker process,
  stream or chunk data, never load more than one instrument-year of minute bars at once.
  If a design needs more memory, say so and offer a chunked version.
- The owner has never used git. Run git yourself; before each git command, say in one plain
  sentence what it will do. Never use `git push --force`, `git reset --hard` or `git clean`.
- Only one session edits `C:\Autotrade` at a time. If files change under you, stop and ask.
- Commands: `python -m pytest -q` (tests) · `python tools/causality_audit.py` ·
  `python tools/claim_check.py <report.md>` · `python tools/spec_map.py` ·
  `demo.bat` (or `python -m algo_lab demo --out results` once the package is installed) ·
  `python tools/feed_check.py` ·
  `python tools/feed_add.py "<file>" --note "<what it is>"` (later material into the feed).
- Session tools: `python tools/doctor.py` (run first in every new session; `--selftest` proves it
  can fail) · `python tools/fox.py` (tries every known cheat; a slip or a newly caught known gap
  fails the run, so keep `KNOWN_GAPS` true) · `python tools/render_report.py T.md OUT.md` (write
  report numbers as `{{results/x.json:key.path|.2f}}`; `--check` names hand-typed ones) ·
  `python tools/sniff.py <file or folder>` (read-only format card, saved under `results/sniff/`).
- Picking the best of several options (horizons, lookbacks, variants): use
  `algo_lab.select.calibrated_argmax`, never a raw maximum (ERRATA E13); a new cheat you think of
  goes into `tools/fox.py` with its catcher and a clean twin.
- Before writing any code that reads files from another Autotrade project, run `sniff.py` on
  them and cite the card; formats are never guessed.
- Experiments: cards in `experiments/ideas/` (`python tools/curate.py check|doc|gallery`). Register
  a card (`curate.py register <id> --author-kind ai --author Claude --model <model>`) BEFORE looking
  at its data; give its claim a `predicate` so the verdict is computed, never typed. Anyone may
  drop a card in `experiments/inbox/`. `python tools/determinism.py module:function` before handoffs.
- Odd market specifications live in `docs/specs/*.toml` (`algo_lab.symbols`): every real value
  has `source` and `retrieved`; test spec- and event-driven features with
  `symbols.point_in_time_test` / `events.point_in_time_test` as well as the deletion test.
- Testing helpers: `algo_lab.sequential` (stop a random test early, validly; audit any p-value
  procedure with `null_rejection_rate`), `algo_lab.calibration` (bands, exact binomial, Brier),
  `algo_lab.controls` (placebo clocks, matched dates, difference-in-differences),
  `algo_lab.carry` (funding on one per-hour scale, two-leg books). Strategies that go short are
  shocked by the short-side museum too; indicator cards report `information_retained`.
- Records: `ledgers/` and `hypotheses/` are hash-chained and append-only; the session watermark
  is checked at Stop; the executor journals every evaluation (`ALGO_TRIAL_JOURNAL`, set in
  settings.json) and screens deflate by it. `anchor_lab.bat` belongs to the owner: never run it to
  seal, never print, read out or relay a code.

## Rules that are never relaxed

1. **Point-in-time.** Anything read at bar t depends only on data known at t. Every new
   indicator, feature, label or classifier ships a deletion test (`algo_lab.causality`).
2. **No number from memory in a load-bearing slot.** Every figure in a report, handoff,
   card, README example or commit message comes from a result file a script produced.
   `tools/claim_check.py` enforces this on reports.
3. **Determinism.** Explicit seeds. Same inputs, same outputs, byte for byte.
4. **One executor.** Every strategy type goes through `algo_lab.executor`. Decide at a
   bar's close, fill at the next open. Positive exposure is long, negative is short.
5. **Verdicts come from one place** (`fitness/compare.py` once it exists). Nothing else
   labels a result IMPROVED.
6. **Every search counts.** Each candidate tried is written to the trial ledger; the
   Deflated Sharpe reads the count. A sweep that skips the ledger is a bug.
7. **Checks must be able to fail.** Each test that guards a rule imports its planted-bad
   fixture from `tests/anti/`. A test that cannot fail for the reason it names is incomplete.
8. **Errata when found.** The moment you find a mistake (yours or the spec's), run
   `python tools/errata_add.py "<what was wrong>" "<the fix>"`. ERRATA.md and
   ASSUMPTIONS.md are append-only; a hook blocks deletions.
9. **Labels.** S0 exact, S1 approximate (fill models, assumed lags, bar-based proxies),
   S2 speculative. Show the label wherever the output is shown.
10. **Holdout.** Test folds have a peek budget; the vault opens once, by a command the
    owner gives, and its result is reported whatever it is.

## How to write (Counterweight)

- No repetition: a point made once is made. Restate only if asked or a value changed.
- Every premise not stated by the owner and not computed is either verified or labelled
  ASSUMED. Ambiguous request: answer the literal reading and add a one-line fork note.
- Answer the request, not a model of the requester. No closing rituals.
- Scope words change output size; superlatives do not.

## Hooks in this repo (`.claude/settings.json`)

- Before Edit/Write: blocks network/order imports and look-ahead patterns in `src/`
  (`.shift(-…)`, `center=True`, `lookahead_on`; opt out per line with
  `# lookahead-ok: <reason>`), deletions from ERRATA/ASSUMPTIONS, hand edits to vault files.
- After Edit/Write: runs the tests related to the edited `.py`; claim-checks reports.
- At Stop: runs the full suite if any `.py` under `src/`, `tests/` or `tools/` changed since the
  last green run, and blocks once if it fails. It cannot hold you on red after that, so a suite
  still red must be reported to the owner in plain words, never described as green. If a hook
  blocks you, fix the cause; never weaken the hook.
- Install once per copy: `python -m pip install -e .` (scripts that import `algo_lab` need it).
- Python on Windows uses the ANSI code page unless told otherwise: name `encoding="utf-8"` on
  every file read and write, and run child Pythons through `tools/_common.run_py`.

## Specs

The build specification lives in `docs/spec/`: kickoff `00_kickoff_v9.md` (the contract),
documents 01–12, anti-spec 05, `errata_specs.md`. Everything else is in `feed/`, nothing set
aside: every project document verbatim, every version, the owner's protocol files, the session
conversation. Read the whole feed (`feed/00_START_HERE.md`, then `feed/FEED_ALL.md`) before M1
and keep `IDEAS.md` (kickoff §0): the coding ideas are yours, the spec is the floor. Use the
`spec-librarian` subagent for quick lookups while working. `python tools/spec_integrity.py`
and `python tools/feed_check.py` confirm both folders are complete. Seed modules already implement
parts of §1b, §3, §4, §5, §9, §25, §26, §32, §38, §67, §69, §186, §194, §228, §233, §237,
§277–§279, §294 and all of §301–§305, §327, §329 and §332; extend them, do not rewrite them.

## Failure-informed defaults (document 11)

- Every evaluation runs through `risk_gate.RiskGate`; never bypass it to make a result look better.
- No genome is promoted without a survival report from `scenarios.survival_report`.
- Shadow sessions and any adapter call `manifest.require` first.
- Text for an AI agent goes through `text_guard.clean`; agent backtests use `anonymize.Anonymiser`
  and record the model's training cut-off.

## Discovery campaigns (document 12)

- The owner may ask for a campaign at any milestone stop: `/campaign`, `/discover-indicator`,
  `/discover-strategy`, `/protocol`; subagents `idea-generator` and `falsifier`.
- Claims about markets come from real data only; synthetic data validates machinery.
- Pre-register each round in the trial ledger; every PROMOTABLE candidate goes to the
  `falsifier`; a round with no survivors is reported as such. Never relax a gate to get a winner.

## Milestone stops

End every milestone with `/handoff`. Never start the next milestone without the
owner's go-ahead.
