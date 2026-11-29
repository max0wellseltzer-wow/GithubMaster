# The bars - a catalog of code restrictions

Each bar: what it KILLS (the obvious move it outlaws), its usual DOOR (the excellent design that stays
legal), how the RECEIPT checks it (`script` = cage_receipt.py measures it; `eye` = you judge it with
evidence), and the workspace strategy it serves (`C:\Autotrade\CODE_DESIGN_STRATEGIES.md` number).
Choose at most three. Invent new ones in the same shape.

Contents: shape bars (1-6) - honesty bars (7-12) - economy bars (13-18) - test bars (19-22)

## Shape bars - how the code is built

### 1. ONE WALK
KILL: two or more passes over the same records; building a list only to filter or count it.
DOOR: a single fold that carries every needed accumulator (a small frozen state, `itertools.accumulate`,
a dict of counters); generators end to end. `ledger/conformance._order_findings` is the house example:
one walk feeds both `commit_order` and `commit_order_each`.
CHECK: eye - name each input and count its traversals. Serves 15, Economist.

### 2. TABLE, NOT TREE
KILL: an `if/elif` ladder keyed on a status, kind, or string.
DOOR: the decision as data - a mapping or tuple of rows `(predicate, verdict, reason)` walked in order;
first match wins; the table is printable, reviewable, and testable row by row.
CHECK: script (deepest nesting) + eye. Serves 32, Auditor.

### 3. NO NEW NOUN
KILL: a new class, module, or file to hold the change.
DOOR: express it through types and modules that already exist; a function beside its closest kin.
Glue stays thinner than either side (philosophy 12).
CHECK: eye (git status shows no new file outside tests). Serves 14, Minimalist.

### 4. NO FLAGS
KILL: a boolean parameter or new config knob that switches behavior.
DOOR: two well-named functions sharing a core, or the variation carried as data (a value, an enum, a
callable). A flag doubles the states a reader must hold.
CHECK: script (boolean defaults added). Serves 32, Maintainer.

### 5. PURE CORE, THIN SHELL
KILL: reading files, the clock, randomness, or the network inside the logic.
DOOR: the core takes values and returns values; the shell (CLI, `__main__`) does I/O and passes `now`,
`seed`, and rows in. The core is then testable without fixtures and replayable forever.
CHECK: script (clock/random calls outside tests and `__main__`) + eye. Serves 7, 8, 22, Clock.

### 6. BUDGET
KILL: sprawl. State N before writing: the core fits in N lines (pick N about half of your PLAIN estimate).
DOOR: find the generalization that makes three cases one; delete what the generalization subsumes.
CHECK: script (net code lines, longest new function). Serves 32, Minimalist.

## Honesty bars - what the code may claim

### 7. ILLEGAL STATES UNREPRESENTABLE
KILL: `Optional` returns that mean "failed", parallel fields that must agree, sentinel values (-1, "").
DOOR: a frozen result that carries a status from a closed vocabulary and the value only when the status
permits it (the house pattern: OK / REFUSED / UNDERPOWERED / TRUTH_UNAVAILABLE with a reason).
CHECK: eye. Serves 1, 16, L0.

### 8. TOTAL
KILL: `else: pass`, a silent default, a `.get(k, 0)` that turns "missing" into "zero".
DOOR: every input class is named and routed; the unknown class is refused with its name. Exhaustive
`match` on the closed vocabulary.
CHECK: script (swallowed excepts) + eye. Serves 2, 19, 27.

### 9. THE REFUSAL TEACHES
KILL: `raise ValueError("invalid input")`.
DOOR: every refusal names the input, the rule it broke, and the next step - the message is the docs.
CHECK: eye (read every raise and status reason aloud). Serves 19, 28.

### 10. UNITS IN THE NAME
KILL: a bare `n`, `window`, `delay`, `size` whose unit a reader must guess.
DOOR: `n_bars`, `trades_exec` (changes of position), `delay_s`, `cost_frac` - or a tiny NewType. The
workspace has already paid for this lesson (entries vs the executor's trades: 30 trades = 269 bars).
CHECK: eye. Serves 9.

### 11. PROVENANCE TRAVELS
KILL: a number that leaves a function without where it came from.
DOOR: results carry their inputs' identity (run_id, content hash, seed, source path) so any number can be
re-derived by someone who does not trust it.
CHECK: eye. Serves 4, 20, Auditor.

### 12. LENS LEAVES NO FINGERPRINT
KILL: a reader that touches mtimes, creates files, or "fixes" what it reads.
DOOR: read through `chain.read_verified`-style paths; any repair is a separate, named, writer action.
CHECK: eye + a test that compares mtimes/bytes before and after. Serves 13, Paranoid.

## Economy bars - what the code costs

### 13. NET-NEGATIVE
KILL: growth. The diff (outside tests) must delete at least as many lines as it adds.
DOOR: the new behavior arrives by removing a special case, merging two near-duplicates, or replacing a
procedure with a table. Strongest on refactors and survivor fixes.
CHECK: script (net code lines <= 0). Serves 15, Minimalist.

### 14. CONSTANT MEMORY
KILL: loading a whole file, chain, or bar series into a list on a 4 GB machine.
DOOR: stream; keep only the window the computation needs (`collections.deque(maxlen=...)`, running sums,
one-row lookbehind). Peak memory independent of history length.
CHECK: eye (state the peak in terms of input size). Serves Economist.

### 15. ZERO DEPENDENCIES
KILL: `import pandas` (or anything not stdlib and not already pinned by this project) for a small job.
DOOR: the stdlib piece that already does it - `statistics`, `bisect`, `heapq`, `itertools`, `csv`,
`decimal`, `fractions`, `graphlib`, `functools.cache`.
CHECK: script (new non-stdlib imports). Serves Economist, Maintainer.

### 16. DETERMINISTIC REPLAY
KILL: output that depends on dict order you did not choose, the clock, or an unrecorded seed.
DOOR: same inputs + same seed -> byte-identical output; sort explicitly; record the seed beside the
result; a test that hashes two runs.
CHECK: script (clock/random) + a replay test. Serves 22, 26.

### 17. IDEMPOTENT BY IDENTITY
KILL: re-running appends duplicates or changes results.
DOOR: key every write by its content or natural identity (bar key, run_id, hash); a second run is a no-op
that says so.
CHECK: a test that runs twice and compares. Serves 26.

### 18. ONE SOURCE
KILL: the same constant, threshold, or list written in two places.
DOOR: derive it (from the config, the contract, the registry); the second site imports or computes it.
CHECK: eye (grep the literal). Serves 15, 18.

## Test bars - what the tests must prove

### 19. NAME THE MUTANT
KILL: tests written to cover lines.
DOOR: every new test is written to kill one named planted bug (`>` -> `>=` at file:line, `and` -> `or`,
a dropped `not`); plant it, watch red, restore, watch green. The project's `mutate` tool re-draws sites.
CHECK: eye - the receipt's MUTANTS line, one row per test. Serves 3, 12.

### 20. THE ORACLE NEVER IMPORTS ITS SUBJECT
KILL: a test whose expected value is computed by the code under test (or its helpers).
DOOR: compute the expected value a second, independent way - by hand, by brute force, by a slower
obvious algorithm (`tv-shapes/tests/test_wire_oracle.py` checks the loop law with its own Tarjan).
CHECK: eye (read the test's imports). Serves 9, 23.

### 21. POSITIVE CONTROL
KILL: a gate tested only on what it should reject.
DOOR: every rejecting test has a known-good twin that the gate must pass, differing in one field.
CHECK: eye. Serves 3, 17.

### 22. BOUNDARY TWINS
KILL: one example per behavior.
DOOR: test at the boundary and one step either side (`t == server_time`, `t = server_time +/- 1`):
this is exactly where the comparison-operator mutants survive.
CHECK: eye. Serves 3, 12, Clock.
