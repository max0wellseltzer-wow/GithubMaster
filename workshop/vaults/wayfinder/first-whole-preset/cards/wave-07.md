# Wave 7: lift, pieces that raise quality for little usage

Index and legend: `../19-the-hundred-cards.md`. A lift piece is judged the other way round from a saver: it must
raise the right-answer rate, and its floor is on cost. None can be tested before tasks exist that bare fails some
of the time (ticket 18, family 10).

### 061 `lift.tests`
- asks: did the repo's own tests pass before "done" was said?
- runs: a Stop hook runs the workspace's one test command; a failure sends the session back with the evidence.
- costs: the test run at each stop.
- rests on: ticket 18, family 10. Nearest neighbour: `gate.base`. The delta: tests, not the check list; evidence trimmed.
- floor: at most one extra turn in the median.
- dies if: no more right answers on the headroom tasks.

### 062 `lift.decider`
- asks: what is the cheapest test that would show this task is not done?
- runs: a UserPromptSubmit line on a task prompt: name the decider before building. A Stop check looks for it having been run.
- costs: about 40 tokens a task.
- rests on: ticket 16, item 31; the SPARK harness, rule 3.
- floor: at most 5% more billed.
- dies if: no more right answers.

### 063 `lift.second`
- asks: does a second, cheap reader of the diff alone catch what the writer missed?
- runs: at stop, a haiku session reads only the diff and the ask, and returns at most five lines. Its cost is recorded (card 042).
- costs: one haiku call a task.
- rests on: F8 (a review found 20 faults in one new piece, 10 confirmed).
- floor: its cost is under 10% of the task's.
- dies if: it catches fewer than one planted bug in two.

### 064 `lift.spark`
- asks: do five standing behaviours raise quality for about a kilobyte?
- runs: installs the SPARK harness's text in the cached start. Text only.
- costs: its bytes at every start (the v0.1 text Max attached is 1,850 bytes, by `ls`).
- rests on: harness `start/spark.md`. Its header gives a pilot result (+14 over control for a 3 KB file); that number is the harness's own and is not checked here.
- floor: start tokens up by no more than its own size.
- dies if: no more right answers, or fewer planted wrong numbers caught, than bare.

### 065 `lift.numbers`
- asks: does every number in the final report come from this session?
- runs: a Stop script: each number in the last reply must appear in a tool result of this session or beside a citation; the others are listed and the report sent back once.
- costs: one script run at stop.
- rests on: SPARK, rule 1; the Controlled Fire harness (trace or discard); receipt-cage.
- floor: under one false flag in 20 numbers; dates and counts of listed items are let through.
- dies if: planted untraceable numbers pass.

### 066 `lift.softgap`
- asks: does the report hide a gap behind a soft word?
- runs: a Stop script flags "should work", "essentially", "to a good approximation" where no test result stands beside them; the session is asked once to name the gap or show the test.
- costs: one script run at stop.
- rests on: Controlled Fire, the soft-gap prohibition.
- floor: at most one prompt a task.
- dies if: the reports get longer and no more right.

### 067 `lift.triage`
- asks: which claims in a docstring or page are checked, known, failed or uncheckable?
- runs: `triage.py <file>` pulls every numeric claim into a list by code; the second reader works under the corpus-triage-spark harness and reports all five bins.
- costs: a second reader's session, only before a commit that adds numbers.
- rests on: ticket 18, proof rule 7; F8; harness `audit/corpus-triage-spark.md`.
- floor: every number in the file is on the list (none skipped by the extractor).
- dies if: it finds no more wrong numbers than a reader with no harness.

### 068 `lift.antigram`
- asks: is this command the start of a mistake made here before?
- runs: each incident's command becomes a rare-trigram signature; a PreToolUse hook says the one-line lesson only on a match. A signature that never fires in N sessions is dropped.
- costs: one hook run a shell call, in milliseconds. No tokens unless it matches.
- rests on: far parent `antigram`; `workshop/bench/incidents.txt`.
- floor: no match on 200 ordinary commands from kept transcripts.
- dies if: `--incidents` replayed catches no more than loading every lesson at start, for more tokens.

### 069 `lift.delta`
- asks: what existing piece is nearest to this new one, and what exactly differs?
- runs: a check on every new installer's docstring: a line `nearest: <piece>; delta: <one sentence>`, and the named piece must exist.
- costs: a check line.
- rests on: Controlled Fire, the nearest-neighbour delta; the README, "No second copy, no rebuild".
- floor: it reads, it never blocks a piece whose nearest is rightly "none" with a reason.
- dies if: the dupes and island checks already stop every rebuild it would.

### 070 `ledger.grades`
- asks: how well is each line of the ledger known?
- runs: each ledger line carries a grade: proved, measured (runs and range stated), one run (a lead), speculation, open. A line built from others takes the weakest grade, by code.
- costs: a few characters a line.
- rests on: SPARK, rule 2; ticket 16, item 37.
- floor: a "one run" line can never be printed as a result.
- dies if: nobody reads the grade: a page quotes a lead as a result and no check stops it.
