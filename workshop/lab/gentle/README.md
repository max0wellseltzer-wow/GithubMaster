# gentle: 14 working models of one bet (13, and one asked for after)

The bet (Max, 2026-12-10): thinking more gently, with less urgency, for longer, with the same budget spent more
gradually, might end up using less. Or more. The thing being slowed is the speed of the model's own thought, with
its intensity and concentration as a second dial.

A session cannot change how fast its model runs. What can be turned is: **stride** (how far one step leaps),
**width** (how much is taken in at once), **spacing** (the time between steps), **concentration** (where effort
goes) and **intensity** (how hard each step is thought). Each model turns one dial and counts what the hurried
way and the gentle way each used.

## Run it

```
python -B workshop/lab/gentle/gentleGHM.py              # the table. 9 models run now (no tokens, about 5 s), 5 from kept readings
python -B workshop/lab/gentle/gentleGHM.py stride       # one model: its bet, its numbers, where it turns
python -B workshop/lab/gentle/gentleGHM.py --write      # the table and every page, into RESULTS.md
python -B workshop/lab/gentle/gentleGHM.py live effort  # SPENDS TOKENS: real sessions (haiku unless --model)
python -B workshop/lab/gentle/gentleGHM.py --selftest
python -m pytest -q workshop/lab/gentle/test_gentle.py
```

The numbers are in `RESULTS.md` (generated, never edited by hand). The verdict is LESS, SAME or MORE for the
gentle way. Where a run has chance in it, the verdict is called by the bench's exact test
(`benchGHM.dealt_chance`): a gap that chance makes more than 1 time in 20 is SAME, whatever the means say.

## The 13

| # | Model | Kind | Dial | Hurried against gentle |
|---|---|---|---|---|
| 1 | `sip` | code strings | width | a list built whole against a generator that stops at the answer |
| 2 | `wald` | statistics | stride | all the flips at once against one flip at a time, stopping when sure |
| 3 | `halving` | where effort goes | concentration | one even spread against a little to all, more to survivors |
| 4 | `cool` | search | stride | keep only improvements against slow cooling, same tries |
| 5 | `crowd` | queue | spacing | retry at once against waiting longer after each refusal |
| 6 | `slowburn` | engineering law | speed | a chip at full speed against its best speed (arithmetic) |
| 7 | `cliff` | price model | spacing | a step every 10 s against one past the cache window (arithmetic on the price list) |
| 8 | `stride` | step size | stride | a long stride against a short one, on clean and on noisy ground |
| 9 | `rest` | replay of this repo's git history | spacing | check at every commit against check once the file has rested |
| 10 | `effort` | live: launch setting | intensity | Claude Code's own effort setting, all five levels; high against low is the pair judged |
| 11 | `pause` | live: hook, and two sittings | spacing | no pause against a pause before every tool call; one go against two sittings 1 min, 6 min, 65 min apart, and the same with a 5-minute cache |
| 12 | `cap` | live: hook and environment | width | reads as it likes against 40 lines a read and 2,000 characters a command |
| 13 | `breath` | live: words, and a tool | stride | told to hurry against given the breath card (`breath.md`); also plain, the first card, burst by words, and the burst tool (`burst.py`: several edits and one command in a single call) |

| 14 | `depth` | live: effort, and GithubMaster stacks | intensity | how deep the work goes on a harder job (`docstring_task.py`): unseen checks missed, by effort level and by stack. Added at Max's ask after the first 13 |

Models 10 to 14 run real Claude Code sessions through the bench's own launcher (`benchGHM.exam_ask`) on one
small repair job (`ledger_task.py`: a 160-line module with three faults, a test the session sees and one it
does not). What is counted is the CLI's own cost figure for the session, in thousandths of a dollar: a weighted
token count in which output and thinking tokens count 5 times an input token, a cache read a tenth and a 1-hour
cache write double. On haiku a job comes to about 3, a third of a cent as the CLI prices it (it prices this
haiku at $0.10 a million input tokens, which was not checked against the price list: read the figure as a
relative measure, not a bill). Their readings are kept in `readings.json` with the
day and the model; a reading is of that job on that model and expires when either changes (article 8). A session
the API cut short (a usage limit, an outage) stays in the readings, marked, and is shown as a count and left out
of the means; nothing is dropped without a word.

`DIALS.md` lists every dial that was found, which of them a hook can turn (none of the ones that change how hard
a session thinks), and which were measured here.

## Play with it

- **Turn a number.** Every model keeps its numbers at the top of its file: `STANDING` in `slowburn.py`, `GOAL`
  and `STEEP` in `stride.py`, the price multipliers in `cliff.py`, `SEATS` in `crowd.py`. Change one, run the model.
- **Add an arm to a live model.** `ARMS` in `effort.py`, `pause.py`, `cap.py` and `breath.py` is a dict of name
  to what that arm's session gets: `settings` (any Claude Code settings, hooks included), `env`, `says` (words
  put before the job), or `sittings` (seconds between two sittings). Then `gentleGHM.py live <model> --arm "<name>"`
  runs that arm alone and keeps the others' readings.
- **Run a live model on another model.** `gentleGHM.py live effort --model sonnet --runs 5`.
- **Add a model.** One file here with `KIND`, `DIAL`, `BET`, `MEANS` and `model(quick) -> dict` (the keys are in
  the docstring of `gentleGHM.py`), and its name in `OFFLINE`. Write `BET` before the first run and do not edit
  it after; a bet that lost is a result.

## What a bet is here

Every model's `BET` was written before its first run (article 5). Lost bets stay as written, and `RESULTS.md`
shows the numbers beside them. The offline models are seeded: the same numbers come out every time, except
`rest`, which replays the last 600 commits and so moves as the repo does.
