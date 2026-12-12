# Wave 14: budget and meters, spend bounded

Index and legend: `../19-the-hundred-cards.md`. Bred cards: each names its two parents and the operator. Nothing here is measured.

### 131 `spend.admit`
- bred: `budget.startgate` x `mistral-spend-governor`, crossover (the start gate checks a session; admission checks each prompt, so a huge paste is flagged before it is read)
- asks: should this prompt be admitted at this size?
- runs: a UserPromptSubmit hook; if the prompt is over N bytes (default 20000) it prints a note asking Max to confirm; never blocks
- costs: 1 hook run a prompt; 0 at start
- rests on: budget.startgate; the found skill on Mistral admission budgets
- floor: 0 false flags on 100 normal prompts
- dies if: Max pastes large prompts every day and ignores the note

### 132 `spend.rates`
- bred: `budget.price` x `cohere-cost-governor`, grafting (the price piece holds prices; the graft adds a dated rates file and a stale check, so no price is hard-coded)
- asks: are the prices in use still current?
- runs: `rates.py check` reads `rates.json` with a `date` field; exits 1 if older than 30 days
- costs: 0 at start; one script run
- rests on: budget.price; the found skill on Cohere pricing (no hard-coded prices)
- floor: exit 0 on a fresh file, 1 on a 31-day-old file
- dies if: budget.price already warns on stale dates

### 133 `spend.cachehit`
- bred: `budget.fresh` x `cohere-cost-governor`, crossover (freshness shows age; the graft shows what share of input came from cache, the figure that moves cost)
- asks: what share of input came from cache?
- runs: a Stop hook; sums `cache_read_input_tokens` over total input in the transcript usage lines; prints one percent
- costs: 1 hook run a turn
- rests on: budget.fresh; the found skill on caching
- floor: matches a hand sum on 5 transcripts
- dies if: the transcript has no usage lines in this client

### 134 `meter.glance`
- bred: `budget.meter` x `budget.tide`, crossover (one status line from the meter's total and the tide's direction (rising or falling), which each lacks)
- asks: what is the state of the budget in one line?
- runs: `glance.py`, a statusline command; prints `spent N / cap M, rising` from `turns.csv`
- costs: 0 at start; one run per redraw
- rests on: budget.meter, budget.tide
- floor: under 30 ms a run
- dies if: it is slower than 100 ms, or the statusline is in use by another piece

### 135 `meter.spark`
- bred: `budget.plot` x `turn-cost-by-tag`, crossover (the plot draws all turns; the spark draws the last 20 in one line and marks META turns)
- asks: what did the last 20 turns cost, at a glance?
- runs: `spark.py`; reads `turns.csv`; prints 20 block characters and `M` under META turns
- costs: 0 at start
- rests on: budget.plot; brain `turn-cost-by-tag`
- floor: the line is 20 characters wide
- dies if: Max reads budget.plot instead on 10 sessions

### 136 `meter.drift`
- bred: `budget.forecast` x `cost-myth-test`, crossover (the forecast is never scored; the myth test scores a claim against a measure; the child scores each forecast)
- asks: how wrong were the forecasts?
- runs: `drift.py`; reads `forecast.log` and the final total; prints the error per task and the mean
- costs: 0 at start
- rests on: budget.forecast; brain `cost-myth-test`
- floor: the mean error is printed with its sample size
- dies if: fewer than 5 forecasts a month, so it never shows a trend

### 137 `meter.outputs`
- bred: `budget.count` x `cost-myth-test`, crossover (the count gives a total; the child names the 5 biggest tool outputs, which is the measured answer to where bytes went)
- asks: which 5 tool outputs were biggest?
- runs: `outputs.py <transcript>`; sorts tool results by bytes; prints 5 lines with tool name and size
- costs: 0 at start
- rests on: budget.count; brain `cost-myth-test`
- floor: the top 5 match a hand check on 3 transcripts
- dies if: the same top 5 appear in budget.count output

### 138 `spend.refund`
- bred: `budget.window` x `token-bank-balance-check`, symbiogenesis (the bank's balance idea joins the window, so unused budget from the last window carries over, capped)
- asks: how much unused budget carries into this session?
- runs: a SessionStart hook; reads last session's left-over from `bank.json`; adds up to 20% of the cap; prints the new cap
- costs: about 60 bytes at start
- rests on: budget.window; brain `token-bank-balance-check`
- floor: the cap never exceeds 120% of base
- dies if: sessions end with nothing left over, so nothing carries

### 139 `spend.halfway`
- bred: `budget.thermostat` x `budget.stop`, meiosis (keeps only the thermostat's trigger and the stop's note: one line at 50%, once, and nothing else)
- asks: has half the budget gone?
- runs: a PostToolUse hook, matcher `*`; on first crossing of 50% of the cap writes a flag file and prints one line
- costs: 1 hook run per tool call
- rests on: budget.thermostat, budget.stop
- floor: exactly one line per session
- dies if: the thermostat already warns at 50%

### 140 `spend.receipt`
- bred: `budget.bill` x `budget.tide`, reassortment (swaps the tide's turn-by-turn view for one end receipt, so each session leaves a one-line record)
- asks: what did this session cost in total?
- runs: a Stop hook on session end; appends `date,turns,tokens,top-tool` to `scratch/spend/receipts.csv`
- costs: 1 hook run a turn; 0 at start
- rests on: budget.bill, budget.tide
- floor: one line per session, none doubled
- dies if: the receipts file is never read in 10 sessions

## Culled in waves 13-14
| candidate | parents x operator | why culled (sterile / depression / mimicry / duplicate of X / not buildable) |
|---|---|---|
| `spend.cohere-twin` | cohere-cost-governor x budget.price | duplicate of spend.rates |
| `spend.mistral-twin` | mistral-spend-governor x budget.cap | duplicate of spend.admit |
| `spend.cost-by-tag` | cost-myth-test x turn-cost-by-tag, graft | sterile: turn-cost-by-tag lightly edited |
| `spend.colio` | cost-myth-test x prompt-portfolio-budget, reassortment | mimicry: borrows names only |
| `spend.pronce` | token-bank-balance-check x prompt-portfolio-budget, meiosis | depression: thinner than both |
| `spend.price-live` | budget.price x any vendor skill, graft | not buildable: needs network |
| `spend.model-pick` | budget.cap x route.ladder | duplicate of route.ladder |
| `spend.compact-cost` | budget.window x compact.window | duplicate of compact.window |
| `spend.cache-lint` | budget.fresh x cache.lint | duplicate of cache.lint |
| `spend.ask-model` | budget.forecast x any model | not buildable: model call |
| `spend.live-bill` | budget.bill x vendor API | not buildable: network |
| `spend.cap-raise` | budget.cap x budget.stop | sterile: budget.cap with a bigger number |
| `meter.bar` | budget.meter x budget.plot | sterile: budget.plot lightly edited |
| `spend.thermo2` | budget.thermostat x budget.lean | depression: thinner than both |
| `spend.tide-turns` | budget.tide x budget.count | duplicate of spend.perturn |
| `spend.fresh-age` | budget.fresh x budget.window | duplicate of budget.fresh |
| `spend.queue-cost` | budget.price x sleep.runner | not buildable: needs a scheduler |
| `spend.tokens-exact` | budget.count x any tokenizer | not buildable: new external program |
| `spend.compare-days` | budget.bill x watch.since | sterile: watch.since lightly edited |
| `spend.farm-budget` | budget.cap x seed-planting (far, farming) | mimicry: borrows a name only |
| `spend.tide-moon` | budget.tide x lunar-calendar (far) | mimicry: no measure beats a parent |

Survival: 20 of 41 candidates (49%).
