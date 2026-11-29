# Riskiest card in PLAN.md section 23

Source: `C:\Autotrade\plans\PLAN.md` at commit ff8421c. Section 23 has two build cards: GT175 (line 3079) and GT176
(line 3094). Everything else in §23 is ledger rows that point to other cards. This was read-only: nothing under
C:\Autotrade was written.

## Answer

**GT175, the impostor laboratory and the Impostor Report, is the riskiest card to build.** GT176 inherits most of
its risk, but GT176 is phase 6 and nothing waits on it. GT175 is phase 3: it is the last card in the phase-3 build
order (PLAN.md line 1762-1763), and its verdict can block a card (`LEAK_OR_SELECTION`). If GT175 goes wrong, it
holds up the first CONFIRM result or, worse, lets a bad one through.

## Evidence (each item checked against files on 2026-10-18)

1. **It depends on more than it declares (S1, read in PLAN.md).** The card lists `depends GT161, GT48`. But its own
   core set and red test need more:
   - The red test needs the **Market-Beta Doppelgänger**. Its ledger row I044 points to §20 X031, and X031's
     "existing code" is `none` (line 2317). It is carded as GT155, which is cost **L** and depends on GT134, GT130,
     GT36 and H-C.
   - The **Stale Twin** (I042) points to X047, which is GT156: cost **L**, with 7 dependencies (H-A, GT43, GT63, GT137,
     GT125, GT120, GT136).
   - The rule "each run is one counted try (H-A)" needs H-A's `try_class`, which is not a declared dependency.
   - The **Reversed Oracle** (I048) has no existing code.

   So a card marked cost M quietly sits on top of two L cards and an amendment.
2. **Neither declared dependency has landed (S1, file checks).**
   - `tv-tests\harness\passport.py` (GT161) does not exist, and GT161 itself depends on GT151 and GT79.
   - `tv-blend\tv_blend\door.py` has no `net_2x` (GT48's 1x/2x output is not there).
3. **Its verdict rule depends on a quantity the door does not produce (S1).** DISTINGUISHED means beating the closest
   impostor "by more than the door's own uncertainty". A search of `door.py` for interval, ci_, bootstrap, stderr and
   uncertain found nothing. `run_once` returns no uncertainty, so the three-way verdict has no defined input yet.
   adversary-eye agrees from a different angle: step 6 ("compare against the door's own uncertainty") was the only
   step it could not attach to any check.
4. **The "existing machinery" has three incompatible interfaces (S1, signatures read).**
   - `tv_blend/causality.py::certify(expr, env, registry)` takes blend expressions and a Series env.
   - `tv-tests/harness/nullmodel.py::null_expectancies(trades, bars_by_asset, cost_per_trade)` takes a trade list
     and has no entry signal.
   - `harness/sensitivity.py` (`cost_fragility`, `most_influential_datapoint`, `best_threshold`) takes callables and
     score sequences.

   The rule "every impostor runs through the same door, same costs, same range" means wrapping all three behind one
   candidate type. The card's files line (`impostors.py` with `report(candidate, impostors)`) does not say what a
   "candidate" is.
5. **Selection risk sits inside the measurement (S2, adversary-eye plus reasoning).** "The closest impostor is the one
   with the highest score." So the impostor set and its builders decide the verdict. Anyone (or any session) who
   adds or drops impostors moves DISTINGUISHED. The card's plants catch "closest chosen as the weakest", but nothing
   freezes the impostor list before the look.
6. **The acceptance cannot be graded by a script (S1, gradable-acceptance).** `--strict --only GT175` printed
   `COUNT 0 assertions (want 4-7)` and `MISSING READING / FAILS IF / KILL`. GT176 printed the same. Both cards say
   "done when: green, pushed, killed (expected, not yet run)", so neither can be checked done without a person.

Why GT176 ranks second (S2): it depends on GT175 plus GT166 (cost M, which depends on GT140, GT141 and GT144), so it
carries everything above. Its own new work, a trait vector from trades, is self-contained, though, and its "full
tournament" grows only as other cards land. Its red-test line is also worded so it contradicts itself ("get
different traits (they must match)"). That is cheap to fix, but it is worth fixing before it is built.

The cheapest way to cut the risk (proposed, not done): make GT175 declare GT155, GT156 and H-A as dependencies, or
take the Beta Doppelgänger and Stale Twin out of the phase-3 core set. Define "the door's own uncertainty" (for
example, a block-bootstrap interval in `run_once`). Freeze the impostor list in the passport before the look.

## Skills used, and why

Maestro runs `d6d6e31581` (Max's wording) and `bfb2273bd4` (a plain restatement, as the SKILL.md advises for unusual
tasks). Reads are recorded in the state ledger.

| order | skill | why | result | rating |
|---|---|---|---|---|
| 0 | skill-maestro | the task said "use your full array of /skills" | 2 pools (44 and 56 skills); no NEW skills since the last look | process |
| 1 | gradable-acceptance [T] | the ranker's top pick for the restatement, and the right fit: it grades a plan card's acceptance | evidence item 6 (0 assertions, 3 fields missing, on both cards) | useful |
| 2 | adversary-eye [T] | the risk in GT175 is a measurement that can be gamed | only step 6 had no check, which pointed me to the missing door uncertainty; the rest was generic | useful (partly) |
| 3 | worms-eye [T] | lists what each step assumes about the steps below it | generic output ("assumes inputs are complete"); it found nothing my file checks did not | unused |
| - | direct file checks (Test-Path, Select-String over door.py, nullmodel.py, sensitivity.py, causality.py, PLAN.md) | no skill verifies a card's "existing code" claims against the repos; this produced the strongest evidence (items 1-4) | | |

## What I passed over

- **concept-card** (rank 1 for Max's wording): the word "card" matched, but its card type is a concept card
  (definition, theory, assumptions) and GT175/GT176 are build cards. That is a keyword hit, not a fit. This was the
  strongest skill I passed over.
- **built-not-wired**: read, but it checks hooks and scheduled jobs, not plan dependencies.
- **incubation-card, prove-the-read, skill-compose**: they park a problem, prove a read and wire pipelines. None of
  them judges risk.
- **abort-modes, lot-acceptance, blame-failure-by-branch, code-cage**: about operations, sampling, failed merges and
  writing code. None of them ranks plan cards.
- **topo-sort**: it would order GT175's dependency chain, but the chain was short enough to follow by hand.

## Notes on the tool

- `maestro.py read <run> <skills> --state DIR` wrote to the right state folder, but it also printed
  `NO_SKILL --state` and `NO_SKILL <dir>`: the `read` subcommand treats the flag and its value as skill names too.
  This is a small parsing bug.
- `adversary_eye.py <file>` needs `--kind plan` for a step file; without it, it fails with "reads a plan, not text".
