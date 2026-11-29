---
name: code-cage
description: Self-imposed restrictions that force excellent code - CAGEWRIGHT (KILL / ANCHOR / LOCK / DOOR / SPARK) applied to programming. Before writing, name the obvious implementation and its three most obvious moves, outlaw them with at most three "bars" (one walk, net-negative diff, pure core, table not tree, illegal states unrepresentable, name the mutant...), prove a legal excellent design still exists, build, then hand in a measured receipt. Use this whenever writing or reworking non-trivial code in C:\Autotrade (any tv-* project, tv_core, experiments, harness), whenever Max asks for magnificent / crafty / efficient / revolutionary / beautiful code or says "cage it", and for any module, CLI, probe, runner, or test suite bigger than a one-line fix - even if nobody says "cage".
---

# code-cage

A restriction inspires when it makes the OBVIOUS answer illegal and keeps an EXCELLENT one possible.
That sentence is Max's (CAGEWRIGHT, via `C:\Autotrade\protocols\INSPIRATION_LIBRARY_v0_1.md` P4); this
skill is its code instance. The obvious implementation is what any model writes on autopilot: two passes,
a boolean flag, a helper class, an `if/elif` ladder, a test that re-imports the code it checks. A cage
forbids those up front so the design has to be invented rather than recalled.

The cage never buys cleverness with honesty. The workspace's L3 heuristic stands above every bar:
**readability outranks cleverness** (`C:\Autotrade\THE_INVARIANTS.md`). Craft must pay rent.

## When to skip
One-line fixes, renames, config edits, docs. A cage on a trivial change is ritual - say "no cage: trivial"
and move on.

## The five steps

### 1. PLAIN - write down the autopilot answer first
In at most five lines of prose (not code): the implementation you would write without this skill.
Then list its three most obvious MOVES - the burned answers. Be honest; the point is to catch yourself.
Typical burned moves: "loop, append to a list, filter the list", "add a `strict: bool` parameter",
"new `XManager` class", "if/elif per status string", "read the whole CSV into memory", "catch Exception
and return None", "test asserts the function's own helper output".

### 2. CAGE - choose at most three bars
Pick bars from `references/bars.md` (read it now; each bar lists what it KILLS, its usual DOOR, and how the
receipt checks it). Every burned move must be made illegal by some bar. Set a severity 1-5:
1 = taste, 3 = the change is rejected if it breaks the bar, 5 = the bar is the whole point of the task.

At most three, because heavier rulebooks breed ritual, not invention (CAGEWRIGHT's pilot finding).
If a bar you want is not in the catalog, invent it in the same shape (KILL / DOOR / CHECK) and say so.

### 3. PRE-CHECK - is the cage real, and is the door open?
- Is the PLAIN answer now illegal? If it is still legal, the cage is decorative: swap a bar.
- Sketch the DOOR in one or two lines: the legal excellent design. If you cannot see one, the cage is
  a wall: lower a severity or swap a bar. A cage with no door produces contortions, not craft.
- Name the SPARK: one line on why this design is worth a builder's attention - what someone reading it
  will learn. If nothing would excite its maker, the cage is too small; a cage that only constrains is
  a style guide.

Write the card (keep it; it goes in the commit body or progress line):

```
CAGE    <task>                                        severity <n>
PLAIN   <the autopilot answer, one line>
BURNED  1) <move>  2) <move>  3) <move>
BARS    <bar> (kills 1)   <bar> (kills 2,3)   <bar> (kills -)
DOOR    <the legal excellent design, 1-2 lines>
SPARK   <what a reader will learn from it>
```

### 4. BUILD - inside the ANCHOR
The ANCHOR is never negotiable and is not one of your three bars; it is the floor every cage stands on.
Distance from the obvious answer WITHOUT correctness scores zero.

- L0: never emit a value you cannot prove - emit a named status instead.
- Never weaken, remove, or route around a test; every test id lands in that project's `tests.json`.
- A new check counts only after it ran red on a known-bad input and green on the known-good twin.
- Match the surrounding code: its naming, comment density, dataclass/frozen style, status vocabulary.
  A brilliant module in a foreign idiom is a maintenance tax.
- Times are tz-aware UTC; readers leave no fingerprints; append-only records are never edited.
- One writer: code lands in a repo only under the pen (`python -m tv_core.writer status` first; build in
  a clone and `tv_core.land` when another session holds it).
- The machine has 4 GB and an hourly tick at :02 that runs ~15 min: keep test runs out of :00-:17.
- Stdlib plus each project's pinned dependencies. A new dependency is a decision for Max, not a bar
  you may bend.

Build the DOOR. When a bar starts to hurt, notice whether it is hurting the design (good - that is the
pressure doing its work) or the reader (bad - that is the cage failing). Pressure is the point; obscurity
is the failure.

### 5. RECEIPT - measure, then pay rent
Run the mechanical half:

```
python <this skill>/scripts/cage_receipt.py <repo-or-clone> [<base-ref>]
```

It reads `git diff` against the base (default `HEAD`, working tree included) and prints: net code lines vs
test lines, new imports (stdlib or not), clock/random calls added outside tests, longest new function,
deepest nesting, boolean-default parameters added, bare or swallowed excepts, prints in library code.
It is a lens: it reads, writes nothing, and decides nothing.

Then the human half, which the script cannot do:

```
RECEIPT  <paste the script's summary line>
<bar>    KEPT | BENT | BROKEN  - <the evidence: a file:line, a number from the receipt>
...
MUTANTS  <test name> kills <the planted bug, e.g. `>` -> `>=` at file:line> - red proven: yes/no
RENT     clearer than PLAIN for the next reader? yes/no - <one line why>
```

RENT decides what ships. If the caged version is not at least as clear as the plain one would have been,
ship the plain one and record the cage as LOST, with the reason. A lost cage reported honestly is a
successful run of this skill; a contorted module shipped to save face is the failure it exists to prevent.
BENT means the bar held in spirit but not to the letter: name where, and why the letter was wrong.

## Reporting to Max
Max reads results, not ceremony. In the user-facing message give: the card's PLAIN -> DOOR in one sentence
each, what was gained in plain words (e.g. "one pass instead of three, no new class, 40 fewer lines"), any
BENT/BROKEN/LOST bar with its reason, and the mutant each new test kills. Keep the full card and receipt
in the commit body.

`python scripts/cage_receipt.py --selftest` checks the receipt tool itself (synthetic sources + a throwaway temp git repo).
