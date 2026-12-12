---
name: lace-cycle
description: The Autotrade build cycle - code from inspiration under self-forged restrictions, so each cycle turns the workspace's records, scars and Max's asks into one proven, connected piece of code on GitHub, plus labelled sketches. Use it for every open-ended coding turn in C:\Autotrade - whenever Max says cycle, keep going, keep coding, build, expand, evolve, improve, "from inspiration", "by ear", "next", or gives a goal without a plan - and at the start of any session asked to move the code toward Max's vision. Also alternates BUILD and EXPLORE generations ("build then explore", alternate) when a long run has drifted into endless exploring with nothing shipped, or endless building with nothing new to build. It sits above the code-cage skill (it forges the cage; code-cage builds inside it).
---

# lace-cycle

The code is the memory. GitHub (main, `wip/<session>/<cycle>` branches, issues), the workspace's chains and
its ledgers ARE the state - do not reorganize files, do not write new tracking documents, do not try to hold the
project in your head. Read the files for inspiration on WHAT to build, HOW, WHY and WHERE; then build.

Max's direction (2026-10-10): quality first, then as much quantity as possible; clean code that needs doing
goes first; build by ear when there is no plan; every piece should make the whole more able to be USED BY
OTHER AIs - a lace that connects, not an island that sits.

## One cycle = one connected, proven piece + whatever sketches the budget allows

1. **SPARK (read-only, minutes, sampled not surveyed).** Pull exactly three things:
   - one item from `references/focus.md` (the current focus list - first unfinished item that is code-doable);
   - one random older file: `git -C C:\Autotrade ls-files "*.md" | shuf -n 1` (or a random old module);
   - the subject lines of the newest 10 commits across the repos (what just changed, what is half done).
   Write ONE line: `SPARK: <focus item> x <what the random file suggests> x <what is half done>`.
2. **FORGE THE CAGE.** Choose at most 3 bars: at least ONE from `references/scars.md` (lessons this workspace
   already paid for), the rest from code-cage's catalog (`.claude/skills/code-cage/references/bars.md`).
   Write code-cage's card: PLAIN, BURNED, BARS, DOOR, SPARK.
3. **NAME THE EDGE (the lace bar - always on).** Before coding, say which existing piece this new code reads
   from and which existing piece (or which AI caller) will consume it: a chain, the registry, a wire probe, a
   CLI/JSON surface, a harness function. If you cannot name both ends, the piece is an island: pick another.
4. **BUILD BY EAR in a clone** (`git clone C:\Autotrade\<repo>` into your scratchpad): the smallest real slice
   that runs end to end on the REAL records (read-only). Behaviour that is a claim gets a test that is red on
   a planted fault first. Prefer extending an existing module over a new one.
5. **PROVE.** Tests red then green; at least three planted mutants, every survivor answered by a test;
   `python .claude/skills/code-cage/scripts/cage_receipt.py <clone>`; run the thing on the live records and keep
   its actual output for the report.
6. **LAND OR PARK.** Holding the pen: `tv_core.land`, the project's check (check_all if tv-core changed),
   push. Not holding it: push the clone to `wip/<session>/<cycle-name>` on GitHub. The commit message carries
   the card, the receipt line, and ONE seed line: `SEED: <the next cycle could ...>` - that line is how this
   cycle's thinking reaches the next one. Nothing may end a cycle living only in a temp folder or in context.
7. **GROW A BAR.** If the cycle hit a trap nobody had named, or found a pattern worth repeating, append one line
   to `references/scars.md` (append-only, dated). The restrictions evolve with the code.
8. **QUANTITY, ONLY AFTER 1-7 ARE DONE.** Spend leftover budget on sketches: `experiments/sketches/
   <yyyy-mm-dd>_<name>.py`, each starting `"""SKETCH (unverified): what it tries; what record it would read;
   how a later cycle would prove it."""`. Sketches are never imported by a project and never claim a result.
   They are raw material for later cycles - quantity with a label, never quantity disguised as quality.

## Always-on restrictions (they hold in every cycle)
- **No file-organizing work.** No new ledger, index or summary document. State goes into commits, chains, the
  existing OPEN_TASKS ledger, or a GitHub issue.
- **Clean first.** If the spark touches a known defect, the defect is this cycle's piece.
- **Status over value (L0).** New outputs are typed records with a status from a closed vocabulary and a one-line
  text render an AI can read; every number carries where it came from.
- **Money discipline.** Nothing loosens a CONFIRM bar; paper only (D22); a finding is EXPLORE until a
  pre-registered look confirms it.
- **One writer.** Check the pen before any write under C:\Autotrade; cloud sessions only push branches.
- **Report results, not questions.** Max delegated codebase choices (D69): decide, do, report. Ask only for what
  only Max holds (facts, money, his own rules, hand tasks).

## Reporting a cycle
Three lines per cycle: what now exists (and on which branch/commit), the live output it produced, the seed.
Sketches get one line in total ("N sketches under experiments/sketches/").

## The tool (ships with this skill)
```
python cycle_check.py --commit-msg msg.txt     # card + receipt + exactly one SEED line, or the problems
python cycle_check.py --selftest
```
```python
from cycle_check import check_commit_message, check_sketch, check_scars_append_only
```
It checks the artifacts a cycle must leave: the commit message carries the card (PLAIN, BURNED, BARS <= 3, DOOR,
SPARK), a receipt line and one non-empty `SEED:`; a sketch sits at `experiments/sketches/<yyyy-mm-dd>_<name>.py` and
opens with the `SKETCH (unverified):` docstring; `references/scars.md` only grew at the end, with dated `-> RULE` lines.
Card fields are accepted in both forms: `PLAIN: text` and code-cage's own column card `PLAIN   text` (name padded
to 8 columns); BARS are split on `;`/`|`, or on runs of two or more spaces in the column form. (Survey 2026-10-24:
the real cycle commit 999e25d carried a full column card and was flagged as missing all five fields.)

## Alternating BUILD and EXPLORE (merged from alternation-of-generations)

A fern alternates two generations, each producing the other; compounding happens at the HANDOFF. **BUILD** (a lace cycle) ships proven, tested, landed code - durable artifacts. **EXPLORE** (`fascination-forge` / `living-prompt`) opens new hypotheses, prompts, candidate crosses - pre-registered, waiting for evidence. Neither may run forever: endless EXPLORE never ships; endless BUILD polishes dead edges.
1. Start in the generation the work needs (just shipped -> EXPLORE; drowning in ideas -> BUILD).
2. End each generation by **seeding the other** and writing it down: BUILD names the questions its result opened; EXPLORE names the single candidate ripe to build.
3. The next cycle germinates that seed. A finding that never seeds a build is sterile; a build that never seeds exploration is a dead end.

```
from generations import check, recommend_next
check(log, max_run=2)    # -> {ok, monoculture, sterile}
recommend_next(log)      # "BUILD" or "EXPLORE"
python generations.py --selftest   # 6/6
```
Flags monoculture (same generation too many times in a row) and sterile generations (ended without naming a seed), and says which comes next.
