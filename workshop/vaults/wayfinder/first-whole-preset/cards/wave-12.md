# Wave 12: ledger, claims, proof and receipts: tracing, rates, gates and copies

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 111 `claims.trace`
- bred: `epidemiologist` x `ledger.refs`, pollination (contact tracing from a case to its sources; refs lists what cites what; the child walks from one wrong claim to every later claim that cited it)
- asks: if this claim is wrong, which later claims lean on it?
- runs: `trace.py ID`. Reads the refs rows, walks the cited-by edges breadth first, prints the ids and the depth. No writes.
- costs: 0 at start; one run a wrong claim.
- rests on: `epidemiologist`, `ledger.refs`.
- floor: none on tasks; its own error: finds every dependent in 5 hand-built chains.
- dies if: it finds a dependent that a grep for the id does not, in fewer than 2 of 10 real ledgers.

### 112 `ledger.actuary`
- bred: `actuarial-scientist` x `ledger.tries`, heterosis (actuary gives a rate from past cases; tries counts attempts; the child gives the chance a claim of this kind stands, from past rows)
- asks: how often does a claim of this kind turn out true?
- runs: `actuary.py KIND`. Reads the tries rows, prints held/total for the kind and for the nearest 2 kinds. Used by a rule line, not a hook.
- costs: 0 at start; one run a question.
- rests on: `actuarial-scientist`, `ledger.tries`.
- floor: none on tasks; its own error: rate within 10 points of a hand count on 5 kinds.
- dies if: with under 20 rows a kind its rate is no better than the overall rate in a hold-out test.

### 113 `proof.fatigue`
- bred: `metallurgist` x `ledger.warm`, crossover (fatigue: a part fails by repeat loads; warm reuses a result; the child counts how many times one receipt is reused and says re-run after N)
- asks: has this receipt been trusted too many times without a fresh run?
- runs: PreToolUse hook, matcher `Read`, on a receipt path. Bumps a counter by path; at the 5th reuse prints one line: re-run before citing.
- costs: 0 at start; one run a receipt read.
- rests on: `metallurgist`, `ledger.warm`.
- floor: right answers do not fall; cost per task does not rise by more than 2%.
- dies if: a stale receipt (edited source) is reused 5 times in 20 seeded tasks and the line does not appear.

### 114 `claims.lineage`
- bred: `lineage-parent-older-check` x `ledger.cite`, crossover (lineage checks a parent is older than its child; cite names a source; the child checks the cited file is older than the claim)
- asks: was the source written before the claim that cites it?
- runs: `lineage.py LEDGER`. For each row, compares the modified time of the cited file with the row's date; prints rows where the file is newer.
- costs: 0 at start; one run a ledger.
- rests on: `lineage-parent-older-check`, `ledger.cite`.
- floor: none on tasks; runs in under 1 second on 500 rows.
- dies if: it finds no row in 3 ledgers that a person did not find.

### 115 `receipts.recall`
- bred: `old-lesson-resurface` x `recall.ledger`, pollination (resurface brings back an old lesson; recall.ledger keeps claims; the child shows the last failed claim whose words match the prompt)
- asks: did a claim like this one fail before?
- runs: UserPromptSubmit hook, no matcher. Matches 3 or more prompt words against failed rows; prints at most one row, 200 bytes.
- costs: 0 at start; up to 200 bytes on a matching prompt; one run a prompt.
- rests on: `old-lesson-resurface`, `recall.ledger`.
- floor: right answers do not fall; no more than 10% of prompts get a line.
- dies if: on 30 repeat tasks the line does not cut repeat errors by one in four, or it fires on over 20% of prompts.

### 116 `proof.gate`
- bred: `rule-edit-gate` x `ledger.armer`, graft (gate stops a rule edit without a reason; armer arms a check; the child blocks an edit to a ledger file unless a receipt id is in the same turn)
- asks: can this ledger file be edited without a receipt?
- runs: PreToolUse hook, matcher `Edit|Write`, path under the ledger folder. Exits 2 with one line if the turn's log holds no receipt id. Else exits 0.
- costs: about 300 bytes at start; one run an edit.
- rests on: `rule-edit-gate`, `ledger.armer`.
- floor: right answers do not fall; false blocks no more than 1 in 50 edits.
- dies if: it blocks a real edit that carried a receipt twice in 20, or lets 2 of 10 bare edits through.

### 117 `claims.carry`
- bred: `yes-but-limit-carry` x `ledger.record`, conjugation (carry passes a stated limit along with a claim; record stores the claim; the child stores the limit in the row and prints it whenever the claim is quoted)
- asks: does the limit travel with the claim?
- runs: `carry.py quote ID`. Reads the row, prints claim and its `limit` field. A row with no limit prints `NO LIMIT`.
- costs: 0 at start; one run a quote.
- rests on: `yes-but-limit-carry`, `ledger.record`.
- floor: none on tasks; the quote adds no more than 60 bytes.
- dies if: over 20 answers that quote rows, those with the limit shown are no less often over-claimed than those without.

### 118 `ledger.refusal`
- bred: `refusal-rows-survival` x `ledger.books`, crossover (survival counts which rows live through a refusal; books lists the ledger copies; the child compares two copies and names the rows dropped)
- asks: which rows vanished between these two ledger copies?
- runs: `refusal.py OLD NEW`. Reads both, prints ids in OLD not in NEW and rows changed in place. No writes.
- costs: 0 at start; one run a copy.
- rests on: `refusal-rows-survival`, `ledger.books`.
- floor: none on tasks; finds all 10 seeded drops in 5 pairs.
- dies if: it finds nothing that `diff` does not.

### 119 `proof.regulator`
- bred: `regulatory-affairs-scientist` x `packet.receipts`, graft (a filing is checked against a list of required parts; receipts builds a packet; the child checks a packet against a `required.txt` list)
- asks: is anything required missing from this packet?
- runs: `regulator.py PACKET_DIR REQUIRED`. Reads the list, tests each name or pattern against the folder, prints the missing ones and exits 1 if any.
- costs: 0 at start; one run a packet.
- rests on: `regulatory-affairs-scientist`, `packet.receipts`.
- floor: none on tasks; no false missing item on 10 complete packets.
- dies if: it adds nothing over `receipts.pair` on 10 packets, in which case drop it.

### 120 `proof.inverse`
- bred: `adversary-eye` x `claims.tests`, crossover (adversary looks for the way a claim breaks; tests runs tests; the child inverts one assert in a copy and checks the test then fails)
- asks: does this test fail when its claim is false?
- runs: `inverse.py TESTFILE`. In a temp copy, rewrites one `==` to `!=` per run for 5 asserts, runs the test, prints how many asserts changed the result. Never edits the real file.
- costs: 0 at start; 5 test runs a file.
- rests on: `adversary-eye`, `claims.tests`.
- floor: none on tasks; the real file is byte-identical after a run.
- dies if: it finds under 1 weak test in 10 real test files, or `mutate.flip` already finds the same ones.


## Culled in waves 11-12
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| `ledger.cites` | ledger.cite x ledger.tries, conjugation | mimicry: borrows cite's name, adds no check |
| `ledger.cides` | ledger.cite x ledger.grades, graft | sterile: grades with one line changed |
| `ledger.gras` | ledger.grades x ledger.tries, reassortment | depression: thinner than both |
| `claim.stades` | ledger.grades x claim-status-labels, heterosis | duplicate of claims.label |
| `verir.grades` | ledger.grades x verifier-payoff-ledger, mutation | duplicate of ledger.payoff |
| `cadger.tries` | ledger.tries x card-build-receipt, heterosis | duplicate of proof.red |
| `claim.status` | ledger.tries x claim-status-labels, mutation | sterile: labels with a count added |
| `one-ar.tries` | ledger.tries x one-ahead-claims, pollination | duplicate of claims.ahead |
| `ledger.trier` | ledger.tries x verifier-payoff-ledger, crossover | duplicate of ledger.payoff |
| `old-receipt` | one-ahead-claims x card-build-receipt, crossover | depression: needs a model to read intent |
| `one-aheadger` | one-ahead-claims x verifier-payoff-ledger, conjugation | not buildable: needs a model to judge a catch |
| `card-buibels` | card-build-receipt x claim-status-labels, conjugation | sterile: label on a receipt, one line added |
| `ledger.sieve` | ledger.record x particle-physicist, crossover | not buildable: no measure for 'signal' without a model |
| `proof.weather` | ledger.asof x climatologist, pollination | mimicry: borrows the name only |
| `ledger.brake` | ledger.armer x automotive-engineer, graft | depression: thinner than ledger.armer |
| `claims.diet` | ledger.grades x food-chemist, crossover | mimicry: no real step carried over |
| `proof.parasite` | ledger.refs x parasitologist, symbiogenesis | duplicate of claims.trace |
| `ledger.stamina` | ledger.warm x exercise-physiologist, heterosis | duplicate of proof.fatigue |
| `claims.crucible` | claims.tests x forecast-outcome-crucible, heterosis | not buildable: needs outcomes after the session |
| `ledger.sentinel` | recall.ledger x single-point-of-failure-code, crossover | not buildable: needs a code graph |
| `receipts.rubric` | packet.receipts x rubric-steering-check, mediant | sterile: rubric with a file list |
| `proof.scoreboard` | ledger.grades x plan-item-leverage-order, mediant | depression: ranks, adds no check |

Survival: 20 of 42 candidates (47%).
