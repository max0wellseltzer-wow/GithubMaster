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
(`benchGHM.dealt_chance`), counted in both directions: a gap that chance makes more than 1 time in 20 is SAME,
whatever the means say. Where both ways met the same draw (the same towns, the same lists) each pair is dealt
within itself. A live verdict is refused (NOT COMPARABLE) when the two arms ran on different models, or are
judged on cost while passing a different share of their runs.

## The 14

| # | Model | Kind | Dial | Hurried against gentle |
|---|---|---|---|---|
| 1 | `sip` | code strings | width | a string that looks at everything against one that stops at the answer |
| 2 | `wald` | statistics | stride | all the flips at once against one flip at a time, stopping when sure |
| 3 | `halving` | where effort goes | concentration | one even spread against a little to all, more to survivors |
| 4 | `cool` | search | stride | keep only improvements against slow cooling, same tries |
| 5 | `crowd` | queue | spacing | retry at once against waiting longer after each refusal, with and without a random share of the wait |
| 6 | `slowburn` | engineering law | speed | a chip at full speed against its best speed (arithmetic) |
| 7 | `cliff` | price model | spacing | a step every 10 s against one past the cache window (arithmetic on the price list) |
| 8 | `stride` | step size | stride | a long stride against a short one, on clean and on noisy ground |
| 9 | `rest` | replay of this repo's git history | spacing | check at every commit against check once the file has rested |
| 10 | `effort` | live: launch setting | intensity | Claude Code's own effort setting, all five levels; high against low is the pair judged |
| 11 | `pause` | live: hook, and two sittings | spacing | no pause against a pause before every tool call; one go against two sittings 1 min, 6 min, 65 min apart, and the same with a 5-minute cache |
| 12 | `cap` | live: hook and environment | width | reads as it likes against Read cut to 40 lines and Bash output to 2,000 characters |
| 13 | `breath` | live: words, and a tool | stride | told to hurry against given the breath card (`breath.md`); also plain, the first card, burst by words, and the burst tool (`burst.py`: several edits and one command in a single call) |
| 14 | `depth` | live: effort, and GithubMaster stacks | intensity | how deep the work goes on a harder job (`docstring_task.py`): unseen checks missed, by effort level and by stack. Added at Max's ask after the first 13 |

Models 10 to 14 run real Claude Code sessions through the bench's own launcher (`benchGHM.exam_ask`) on one
small repair job (`ledger_task.py`: a 163-line module with three faults, a test the session sees and one it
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

## The bets, settled (2026-12-11)

17 bets (14 models; `breath` made 4), 42 claims: 33 held, 7 lost, 1 half and half, 1 not settled.

| Model | Claim | Came out |
|---|---|---|
| sip | fewer than half the items | held: 30% (11,937 of 40,200). On the one pair where chance places the answer it is 58%, not under half |
| sip | same answers | held |
| sip | where the answer is not there, both look at everything | held, for the one pair that can miss |
| wald | about half the flips | held: 138 of 266 |
| wald | at the same error rates | held: 3.9% against 4.5%, the same within the noise |
| wald | some slow decisions take longer | held: 10% |
| halving | a better pick at the same 243 pulls | held: regret 37.7 against 71.6 |
| halving | all in picks best and costs 9 times as much | held: regret 19.7 |
| cool | shorter than the quench at 40,000 tries | held: shorter on 12 of 12 sets of towns. First called SAME by a test that ignored the pairing |
| cool | not shorter at 2,000 tries | held: 5.671 against 5.674, shorter on 6 of 12 |
| cool | a quench restarted 8 times lands between | half: between at 40,000 tries (5.223), far behind both at 2,000 (8.933) |
| crowd | fewer than a third of the requests | lost: 37% (785 of 2,100) |
| crowd | more than twice as long | held: 46 ticks against 20 |
| slowburn | half speed, 40% less energy | held: 0.60 |
| slowburn | a tenth of full speed costs double | held: 2.01 |
| slowburn | a best speed that is not the slowest | held, by construction |
| cliff | a slow pace inside the window costs the same | held |
| cliff | one step past the window costs several times more | held: 6.1 times |
| cliff | a batch is cheaper than no cache, dearer than a warm cache | held |
| stride | on noisy ground 0.3 arrives and 0.9 never does | held, because the goal is under the height 0.9 hovers at; with half the noise 0.9 arrives first |
| stride | on clean ground 0.9 arrives about three times sooner | held loosely: 2.5 times (117 against 294) |
| stride | starting long and shortening does well on both | held for the schedule tried (220 and 117); halving every 50 steps takes 1,801 |
| rest | fewer than half the checks | lost: 97% (15,132 of 15,542). The 75% first shown counted the edges of a shallow clone as commits |
| effort | low effort costs less than high | held: 2.89 against 4.35, chance 0.008 |
| effort | the job still passes | held: 5 of 5 |
| effort | it thinks less | held: 419 thinking tokens against 1,105 |
| effort | not more turns | held: 5.4 against 7.4 |
| pause | a pause before every tool call changes the seconds and nothing else | held: 3.3 against 3.0, chance 0.111 |
| pause | two sittings cost more than one go | held: 13.2 against 3.0 |
| pause | a silence of 6 minutes costs the same as 1 minute | held: 13.7 against 13.2 |
| pause | after 65 minutes the second sitting costs clearly more | not settled: both runs were cut short by the weekly limit |
| cap | the capped session makes more turns | held: 10.6 against 6.6 |
| cap | and costs more | held: 5.10 against 3.19, chance 0.008, on the second design of the arm |
| breath 1 | hurry, plain and breath come out the same | lost: breath 3.39 against hurry 2.86, chance 0.024; the first card cost 64% more |
| breath 2 | the card as it stands costs less than the first card and does not beat plain | held: 3.4 against 4.7; plain 3.3 |
| breath 3 | burst by words takes about 4 turns against 6 | lost: 6.0 |
| breath 3 | with low effort it is at least 25% under plain | lost: 10% under (2.94 against 3.27) |
| breath 4 | with the burst tool a session takes 3 to 4 turns, with the same passes | held: 3.6 turns, 5 of 5 |
| breath 4 | and costs at least 30% less than plain | lost: 28% more (4.18 against 3.27) |
| depth | low effort misses at least twice as many unseen checks as xhigh, and xhigh fewer than 3 | held: 1.47 against 0 |
| depth | no stack changes the depth by more than one check | held by the letter (bare 0.8, frugal 0.3, lean 0, quality 0); frugal against bare is not called (0.107) |
| depth | no arm gets every run fully right | lost: xhigh, high, lean and quality did, 5 of 5 each |

## What the skeptics changed (2026-12-11)

Eleven of the models were read by a skeptic each, told to break them. Each finding was checked again before
anything was changed. What moved:

- **The verdict rule** called a difference 1 time in 10, not 1 in 20: it tested each direction apart. It now
  counts both. `pause` (0.056 one way) stays SAME at 0.111.
- **`rest`** lost most of its result: 16 of the 600 commits were the edges of a shallow clone and showed the whole
  tree as changed. Without them the saving is 3%, not 25%; among the 585 files changed more than once it is 18%.
- **`cool`** gained one: dealt pair by pair, slow cooling beats the single quench on every set of towns. Against
  a quench restarted 8 times it is not called (8 of 12).
- **`crowd`**: waiting longer without the random share sends exactly as many requests (2,100) and takes 959
  ticks. The saving is the spread, not the wait.
- **`sip`**: one hurried string was a straw man. The headline went from -80% to -70%.
- **`stride`**: the long stride loses only because the goal sits under the height it hovers at.
- **The easy job's grading** let three wrong mends through. Stronger checks were added, and the edits of the 138
  kept sessions that can be replayed were replayed against them: all pass. 14 sessions changed the file by a
  command and could not be replayed.
- Words: `MEANS`, `price` and `edge` on most models now say what the run showed and no more.

Not done: the skeptics for `pause` and `breath`, and the second reader for every model, did not finish (the
account's weekly limit). Those two models have not been read by a skeptic.
