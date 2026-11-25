# Wave 1: the measures every later wave is judged by

Index and legend: `../19-the-hundred-cards.md`. F = a finding, S = a source, both numbered as in ticket 18.
Every size under "costs" is a limit the selftest holds, not a measurement.

### 001 `ledger.run`
- asks: where is the record of this run, and what was decided from it?
- runs: one command, `ledger_run.py add --arm --task --model --row --transcript --decided`; appends one line to the repo's ledger in the change-log form of card 002. No hook.
- costs: 0 bytes at start, 0 hook runs. One process a recorded run.
- rests on: ticket 18, proof rule 7 ("Every run is recorded"); F5 (a helper's cost was outside the row).
- floor: no run is recorded twice and none is lost: 200 adds from two processes at once give 200 lines.
- dies if: a session asked "which run decided X" answers faster or as rightly from `usage.txt` alone.

### 002 `memory.changelog`
- asks: what is the value of this fact now, and what was it on a given date?
- runs: `changelog.py`: a file form (L1 = one current value a fact, L2 = one row a change, `was ... until DATE because WHY`), a checker, and `asof DATE`, answered by code with no model. A library card 001 and 071 import.
- costs: 0 at start, 0 hooks.
- rests on: language assignment 2; S11 (facts that keep when they were true); `TESTS.md` is this form kept by hand.
- floor: `asof` is right on 20 of 20 dated questions about `TESTS.md`; a file with two current values for one fact is refused.
- dies if: the checker passes a file a reader gets wrong, or `asof` misses one of the 20.

### 003 `ledger.refs`
- asks: does every task's grade still have exactly one right answer?
- runs: `refs.py rerun`: each exam sheet keeps a reference solution; the command applies it to a clean copy and expects PASS, and expects FAIL on the committed repo. One line for `config/checks.txt` (Max adds it).
- costs: 0 at start. Seconds a sheet at commit time.
- rests on: F6 (a new preset made a grade ambiguous), F9 (false passes), system 10.
- floor: replaying commit `114e610`'s ambiguity makes the rerun fail; no sheet that is sound is reported.
- dies if: the replay is not caught.

### 004 `ledger.armer`
- asks: does a saver act on the waste it claims to fix, and stay quiet where there is none?
- runs: `armer.py <piece>`: feeds the piece's hook one planted transcript built to waste in its way, and one with none; counts the times it acted on each. No model.
- costs: 0 at start, 0 hooks.
- rests on: far parent `armer`; the EVO harness, 3(e): run the search on pure noise, and if noise wins, fix the gate.
- floor: a piece that acts on the quiet transcript is reported BREACHED, every time.
- dies if: a saver that costs in the bench (reads.fence, F2) passes both runs: then the gate tells nothing the bench does not.

### 005 `recall.exam`
- asks: did a recall piece really beat another, or is it a tie?
- runs: `recall_exam.py`: frozen questions in a file the piece's author did not write, both arms answered blind, paired sign test, prints WIN, LOSS or TIE with the counts.
- costs: 0 at start. Model calls only when run, and it prints their cost.
- rests on: F12 (most headlines of the map contest were ties); the corpus-triage-spark harness, rule 3 (recompute; the author's numbers are hypotheses).
- floor: two identical arms are called TIE in 20 of 20 trials.
- dies if: it calls a winner between two identical arms.

### 006 `budget.bill`
- asks: what did this finished session cost, by kind of token, and at which turn did the cache break?
- runs: `bill.py <transcript>`: reads the usage of every request, prices each kind from one price table, names every turn whose cache read fell to near zero.
- costs: 0 at start, 0 hooks.
- rests on: S1, S2 (what rewrites a cache), S3.
- floor: its total is within 1% of the bench row's `cost_list_usd` on 10 kept transcripts.
- dies if: the total is off by more than 1% and the cause is not a price the table lacks.

### 007 `budget.meter`
- asks: what will the next turn cost?
- runs: a status line script and a Stop hook write one file, `.claude/price.json`: context tokens, read price, the price of the next request. Other pieces read the file; none recomputes it.
- costs: 0 bytes at start. One hook run a reply, under 50 ms.
- rests on: S1, S3; the price layer of ticket 18 (the contract is Max's to approve before a second piece reads the file).
- floor: the published price is within 5% of what `budget.bill` later says that turn cost.
- dies if: it is more than 5% off on a long task.

### 008 `budget.count`
- asks: how many real tokens is this text?
- runs: `count.py`: asks the real counter once a text and keeps the answer by content hash, so a text is never counted twice. With no key it says "not counted" and gives no estimate.
- costs: 0 at start, 0 hooks.
- rests on: F11 (a proxy said 43% where the real counter said 38%).
- floor: it never prints a proxy number as a count.
- dies if: no piece ends up calling it.

### 009 `cache.lint`
- asks: does anything a session loads at start change between two starts?
- runs: `cache_lint.py <repo>`: runs every SessionStart hook twice a minute apart, diffs the bytes, names the line that moved (a time, a counter, an order).
- costs: 0 at start, 0 hooks. A check line.
- rests on: S4 (where the dynamic text sits decides the saving); ticket 16, item 8; system 1.
- floor: a planted timestamp in a hook's text is named; the repo's own stable hooks pass.
- dies if: a real cache break at the start goes unnamed.

### 010 `ledger.control`
- asks: is this saving measured against today's bare, or last week's?
- runs: `--rent` learns one rule: a saving whose bare rows are older than N days, or from another sheet label, is printed STALE. A practice of the ledger, not an invention.
- costs: one bare run a round (it prints that cost).
- rests on: far parent `shadol` (prior art: exists); `TESTS.md` [rule-round].
- floor: a verdict is never changed by it, only marked.
- dies if: bare's cost does not drift between rounds on one sheet: then the mark is noise.
