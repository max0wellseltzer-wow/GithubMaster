# Wave 13: budget and meters, spend made visible

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 121 `spend.perturn`
- bred: `budget.meter` x `turn-cost-by-tag`, graft (gives the meter a per-turn figure; the meter gives only a session total, the skill only tagged turns)
- asks: what did this one turn cost?
- runs: a Stop hook; reads the transcript tail, estimates tokens as bytes/4 since the last prompt, appends `turn,tokens` to `scratch/spend/turns.csv`
- costs: 1 hook run a turn; 0 at start
- rests on: budget.meter, S18 meter numbers; brain `turn-cost-by-tag`
- floor: the estimate is within 25% of the logged usage on 20 turns
- dies if: no turn's estimate is within 25% of the logged usage in 15 of 20 turns

### 122 `spend.tags`
- bred: `budget.bill` x `turn-cost-by-tag`, crossover (takes the bill's session sum and the skill's tag split, so META cost shows as a share of the bill)
- asks: what share of the bill was process work, not task work?
- runs: `tags.py` reads `turns.csv` and the prompt tags (META, WORK); prints cost per tag and the META share
- costs: 0 at start; one script run
- rests on: budget.bill; brain `turn-cost-by-tag`
- floor: tag shares sum to the bill within 1%
- dies if: Max does not change a habit after seeing the META share on 5 sessions

### 123 `spend.myth`
- bred: `cost-myth-test` x `budget.count`, conjugation (passes the myth test's measure-before-claiming into the counter, so a cost claim comes with a count)
- asks: is this cost claim true, in bytes?
- runs: `myth.py <path-or-skill-dir>` prints bytes and tokens (bytes/4) of what loads at start versus on call
- costs: 0 at start
- rests on: brain `cost-myth-test`; budget.count
- floor: agrees with budget.count on 20 files, within 1 token
- dies if: budget.count already prints the same split

### 124 `spend.split`
- bred: `prompt-portfolio-budget` x `budget.cap`, crossover (the cap alone is one number; the split fixes how much is for the hard question and how much for cheap probes)
- asks: how is the budget split between the main task and probes?
- runs: a SessionStart hook reads `split.json` (Max sets it, default 80/20) and prints two caps; a PreToolUse hook on Task counts probe spend against the probe cap
- costs: about 120 bytes at start; 1 hook run per Task call
- rests on: brain `prompt-portfolio-budget`; budget.cap
- floor: the main cap is never cut below 80% of the total
- dies if: probes stay under their cap on 10 sessions without the hook

### 125 `spend.bank`
- bred: `token-bank-balance-check` x `budget.bill`, reassortment (swaps the bill's sum for the skill's line count, so a log shows which entries record budget)
- asks: which progress lines record a budget and which only record work?
- runs: `bank.py <log>` counts lines with a token figure against lines without; prints the two counts
- costs: 0 at start
- rests on: brain `token-bank-balance-check`; budget.bill
- floor: counts match a hand count on 3 logs
- dies if: a plain grep for digits gives the same counts

### 126 `spend.subagent`
- bred: `budget.count` x `budget.stop`, crossover (counts what a subagent returned and stops at a limit; neither parent sees subagent results)
- asks: how much did subagents return to the main thread?
- runs: a PostToolUse hook, matcher `Task`; adds result bytes to `scratch/spend/sub.json`; at the limit it prints a stop note
- costs: 1 hook run per Task call; 0 at start
- rests on: budget.count, budget.stop
- floor: the sum equals the sum of result bytes on 10 Task calls
- dies if: the main meter already includes the figure

### 127 `spend.reads`
- bred: `budget.window` x `budget.lean`, mediant (sits between the window's size and the lean rule: a running total of bytes read, with a warning at a share of the window)
- asks: how much of the window have reads used?
- runs: a PostToolUse hook, matcher `Read`; adds file bytes to a total; at 40% of the window prints one line
- costs: 1 hook run per read
- rests on: budget.window, budget.lean
- floor: the warning fires once, not on every read
- dies if: reads under 40% on 10 sessions, so it never fires

### 128 `spend.burn`
- bred: `budget.forecast` x `budget.meter`, mediant (the forecast gives a total, the meter a past; the burn rate gives turns left at the current pace)
- asks: how many turns are left at this pace?
- runs: a UserPromptSubmit hook; reads `turns.csv`; prints `turns left: N` from the mean of the last 5 turns
- costs: about 20 bytes a prompt; 1 hook run a prompt
- rests on: budget.forecast, budget.meter
- floor: N is within 30% of the real count on 10 sessions
- dies if: it is off by more than 30% on 5 of 10 sessions

### 129 `spend.abort`
- bred: `budget.stop` x `bright-data-usage-governor`, grafting (grafts abort thresholds per tool kind onto the stop rule, so one noisy tool cannot use the whole budget)
- asks: which tool kind is eating the budget, and when does it stop?
- runs: a PreToolUse hook; counts calls per tool name; denies the call past a limit in `abort.json`
- costs: 1 hook run per tool call; 0 at start
- rests on: budget.stop; the found skill on Bright Data governance (units, abort thresholds)
- floor: 0 denied calls on a task under the limits
- dies if: a task is blocked that finished within budget when run without it

### 130 `spend.attrib`
- bred: `budget.bill` x `alchemy-compute-governor`, crossover (gives the bill a split by workload (top directory touched), which neither the bill nor the skill gives alone)
- asks: which part of the repo took the spend?
- runs: a Stop hook; maps each tool call's path to its top directory; adds bytes per directory; prints the top 3
- costs: 1 hook run a turn
- rests on: budget.bill; the found skill on Alchemy workload attribution
- floor: directory bytes sum to the tool bytes
- dies if: every call touches the same one directory, so the split says nothing
