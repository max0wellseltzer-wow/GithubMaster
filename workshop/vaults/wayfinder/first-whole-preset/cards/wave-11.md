# Wave 11: ledger, claims, proof and receipts: checks on what an answer says it knew

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 101 `claims.ahead`
- bred: `ledger.cite` x `one-ahead-claims`, crossover (cite checks a claim has a source; ahead checks the source came first; the child flags claims with no evidence earlier in the same turn, which neither does)
- asks: did the answer claim an outcome before any tool result in that turn showed it?
- runs: Stop hook, no matcher. Reads the last turn from the transcript path in the hook input; finds sentences with outcome words (passed, fixed, works, built) and checks a tool result sits before each. Writes one line to stderr naming the unbacked sentences.
- costs: about 600 bytes at start (one rule line), one hook run a turn.
- rests on: `ledger.cite`, `one-ahead-claims`.
- floor: right answers on the wide task fall by no more than 1 question in 20; no more than 2 false flags in 50 turns.
- dies if: on 50 hand-marked turns it misses more than a third of the unbacked claims, or flags more than 10% of backed ones.

### 102 `claims.label`
- bred: `claim-status-labels` x `ledger.grades`, graft (labels the rows of a table; grades gives a grade by evidence; the child puts a RAN/READ/ABSENT label on each claim line in a final answer and refuses none)
- asks: which claim lines in the answer say how they were known?
- runs: `label.py FILE`, or Stop hook. Reads the answer text, tags each line with a number or a path as RAN, READ or ABSENT by matching the tool log, and prints the lines that carry no tag.
- costs: 0 at start as a script; about 400 bytes if run as a Stop hook.
- rests on: `claim-status-labels`, `ledger.grades`.
- floor: right answers do not fall; the answer grows by no more than 5% in tokens.
- dies if: a reader who sees the labels does not catch more wrong claims in 20 seeded answers than a reader who does not.

### 103 `receipts.pair`
- bred: `receipts-need-a-ledger` x `packet.receipts`, heterosis (one finds stems with one artifact only; the other builds the receipts; the child checks the packet before it is sent and names the single-artifact stems)
- asks: does every receipt in this packet have a second artifact that backs it?
- runs: `pair.py PACKET_DIR`. Reads every file name in the folder, groups by stem, prints each stem with fewer than two artifacts. Writes nothing.
- costs: 0 at start; one run a packet.
- rests on: `receipts-need-a-ledger`, `packet.receipts`.
- floor: packet build time rises by no more than 1 second on 100 receipts.
- dies if: on 10 packets with 5 seeded lone stems it finds fewer than 5 of 5 on any packet, or flags a complete stem.

### 104 `proof.red`
- bred: `card-build-receipt` x `claims.tests`, crossover (receipt wants a red run then a green run; tests runs tests; the child checks the order in one log)
- asks: did this test fail before it passed?
- runs: `red.py LOG`. Reads a test log with several runs; checks a run with failures comes before a run with none, and that the failing names are the passing names. Prints OK or the missing half.
- costs: 0 at start; one run a card.
- rests on: `card-build-receipt`, `claims.tests`.
- floor: none of its own; it only reads logs. It must not take more than 1 second.
- dies if: on 20 logs (10 with a green-only history) it passes a green-only log, or fails a log with both runs.

### 105 `ledger.payoff`
- bred: `verifier-payoff-ledger` x `ledger.tries`, heterosis (payoff sets verifier cost against catches; tries counts attempts; the child gives tokens spent per catch by task kind)
- asks: did the verifier runs on this kind of task catch enough to pay for themselves?
- runs: `payoff.py LEDGER`. Reads the tries rows and a catches column; prints cost per catch by task kind and the kinds that caught nothing.
- costs: 0 at start; one run a week.
- rests on: `verifier-payoff-ledger`, `ledger.tries`.
- floor: none on tasks; it is a measure and its floor is its own error: cost per catch within 5% of a hand count on 20 rows.
- dies if: over 3 task kinds it reaches the same keep or cut as a plain total, so it adds nothing.

### 106 `proof.assay`
- bred: `assayer` x `ledger.grades`, graft (assayer takes a sample and tests it for purity; grades gives a grade by evidence; the child re-checks 3 random cited lines and sets the grade from how many hold)
- asks: how many of this answer's cited lines are really there?
- runs: `assay.py ANSWER`. Picks 3 cited `path:line` marks by a fixed seed, opens each file, checks the quoted text is on that line, prints held/3.
- costs: 0 at start; 3 file reads a run.
- rests on: `assayer`, `ledger.grades`.
- floor: none on tasks; its own error: agrees with a full check on 30 answers in at least 27.
- dies if: over 30 answers a 3-line sample misses a bad citation more than 3 times in 10.

### 107 `ledger.tolerance`
- bred: `ledger-tolerance-audit` x `ledger.control`, crossover (audit lists what a ledger command accepts; control keeps a control row; the child feeds a ledger bad rows and reports which pass)
- asks: what bad rows does the ledger accept without complaint?
- runs: `tolerance.py LEDGER_CMD`. Writes 8 malformed rows to a temp copy (missing field, repeat id, future date), runs the verify command on each, prints those that pass. Never touches the real ledger.
- costs: 0 at start; one run when the ledger code changes.
- rests on: `ledger-tolerance-audit`, `ledger.control`.
- floor: none on tasks; the real ledger is byte-identical after a run.
- dies if: it finds nothing that a read of the verify code did not, on 3 ledger versions.

### 108 `claims.never`
- bred: `limits-claim-vs-test-evidence` x `claims.tests`, mediant (claims in the middle of both: absolute words in a doc counted against test names that cover them)
- asks: which 'never' and 'always' lines have no test behind them?
- runs: `never.py DOC TESTDIR`. Finds lines with never, always, all, none; looks for a test whose name or body shares two of its nouns; prints the lines with no match.
- costs: 0 at start; one run a doc.
- rests on: `limits-claim-vs-test-evidence`, `claims.tests`.
- floor: none on tasks; false matches no more than 20% on 40 lines.
- dies if: on 40 hand-marked lines it agrees with the hand mark on fewer than 28.

### 109 `ledger.drift`
- bred: `ledger.asof` x `drift-anchor-math-session`, symbiogenesis (asof says what was true at a date; anchor holds a fixed point; the child stores a file hash with each row and says which rows now point at changed files)
- asks: which ledger rows rest on a file that has changed since?
- runs: SessionStart hook. Reads each row's `path` and `sha` columns, hashes the file, prints the count of stale rows and the first 3 ids.
- costs: about 200 bytes at start when stale rows exist, else 0; one run a session.
- rests on: `ledger.asof`, `drift-anchor-math-session`.
- floor: session start time rises by no more than 0.2 seconds on 200 rows; right answers do not fall.
- dies if: stale rows it reports are not stale on 10 of 10 hand checks, or it finds none in a repo where 5 were edited.

### 110 `receipts.census`
- bred: `failed-step-census` x `ledger.record`, crossover (census counts failed steps by kind; record writes a row; the child writes a row for each failed tool call and prints counts by kind)
- asks: which kinds of step fail most in this workspace?
- runs: PostToolUse hook, matcher `Bash|Edit|Write`, fires on a non-zero result only. Appends tool, exit code and first 80 bytes of error to one ledger file. `census.py` prints counts.
- costs: 0 at start; one append a failed call.
- rests on: `failed-step-census`, `ledger.record`.
- floor: a tool call takes no more than 20 ms longer; no slower on the long task.
- dies if: over 20 sessions the top kind of failure is one the user already knew, and no rule follows.

