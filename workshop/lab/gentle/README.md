# gentle: 16 working models of one bet (13, and three asked for after)

The bet (Max, 2026-12-10): thinking more gently, with less urgency, for longer, with the same budget spent more
gradually, might end up using less. Or more. The thing being slowed is the speed of the model's own thought, with
its intensity and concentration as a second dial.

A session cannot change how fast its model runs. What can be turned is: **stride** (how far one step leaps),
**width** (how much is taken in at once), **spacing** (the time between steps), **concentration** (where effort
goes) and **intensity** (how hard each step is thought). Each model turns one dial and counts what the hurried
way and the gentle way each used.

## Run it

```
python -B workshop/lab/gentle/gentleGHM.py              # the table. 9 models run now (no tokens, about 5 s), 7 from kept readings
python -B workshop/lab/gentle/gentleGHM.py stride       # one model: its bet, its numbers, where it turns
python -B workshop/lab/gentle/gentleGHM.py pace         # how to set a session to a pace, and what each pace measured
python -B workshop/lab/gentle/gentleGHM.py --write      # the table and every page, into RESULTS.md
python -B workshop/lab/gentle/gentleGHM.py live effort  # SPENDS TOKENS: real sessions (haiku unless --model)
python -B workshop/lab/gentle/gentleGHM.py --selftest
python -B -m pytest -q -p no:cacheprovider workshop/lab/gentle/test_gentle.py
```

The numbers are in `RESULTS.md` (generated, never edited by hand). The verdict is LESS, SAME or MORE for the
gentle way. Where a run has chance in it, the verdict is called by the bench's exact test
(`benchGHM.dealt_chance`), counted in both directions: a gap that chance makes more than 1 time in 20 is SAME,
whatever the means say. Where both ways met the same draw (the same towns, the same lists) each pair is dealt
within itself. A model whose bet names several pairs of arms is held to 1 in 20 over all of them. A live
verdict is refused (NOT COMPARABLE) when the two arms ran on different models, or are judged on cost while a
run of either did not pass.

## The 16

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
| 11 | `pause` | live: hook, and two sittings | spacing | no pause against a pause before every tool call; one go against two sittings 1 min, 6 min and 65 min apart (the last has no reading), and 1 min and 6 min apart with a 5-minute cache |
| 12 | `cap` | live: hook and environment | width | reads as it likes against Read cut to 40 lines and Bash output to 2,000 characters |
| 13 | `breath` | live: words, and a tool | stride | told to hurry against given the breath card (`breath.md`); also plain, the first card, burst by words, and the burst tool (`burst.py`: several edits and one command in a single call) |
| 14 | `depth` | live: effort, and GithubMaster stacks | intensity | how deep the work goes on a harder job (`docstring_task.py`): unseen checks missed, by effort level, by stack, and by the lean stack with one piece left out |
| 15 | `layers` | live: effort and stacks, a deeper job | intensity | the same arms on a job that asks in four layers (`layers_task.py`) |
| 16 | `gear` | live: a hook that rewrites the settings | intensity | a session left at its effort level against one whose hook rewrites the level mid-session |

Models 10 to 16 run real Claude Code sessions through the bench's own launcher (`benchGHM.exam_ask`). Models
10 to 13 work on one small repair job (`ledger_task.py`: a 163-line module with three faults, a test the
session sees and one it does not), and what is counted is the CLI's own cost figure for the session, in
thousandths of a dollar: a weighted token count in which output and thinking tokens count 5 times an input
token, a cache read a tenth and a 1-hour cache write double. On haiku a job comes to about 3, a third of a cent
as the CLI prices it (it prices this haiku at $0.10 a million input tokens, which was not checked against the
price list: read the figure as a relative measure, not a bill). Models 14 and 16 work on the harder job
(`docstring_task.py`) and model 15 on the four-layer one; 14 and 15 count unseen checks missed, with the cost
beside it.

Readings are kept in `readings.json`, each row with its own day and model; readings on a model other than haiku
sit apart (`depth@sonnet`). A reading is of that job on that model and expires when either changes (article 8).
A session that was cut short (a usage limit, an outage, a launcher that raised) stays as a marked row, is shown
as a count and is left out of the means. A rerun of an arm replaces that arm's rows unless `--add` is given.
"Requests" on a page are round trips to the model, counted from the transcript; the CLI's own "turns" is tool
calls plus one.

`DIALS.md` lists every dial that was found, which of them a hook can turn (none of the ones that change how hard
a session thinks), and which were measured here.

## Play with it

- **Ask for a pace.** `gentleGHM.py pace` prints, for quick, plain, steady, deep and deepest, the setting that
  makes it and what it measured: how often the harder job came out fully right, and what a job cost.
- **Turn a number.** Every model keeps its numbers at the top of its file: `STANDING` in `slowburn.py`, `GOAL`
  and `STEEP` in `stride.py`, the price multipliers in `cliff.py`, `SEATS` in `crowd.py`. Change one, run the model.
- **Add an arm to a live model.** `ARMS` is a dict of name to what that arm's session gets: `settings` (any
  Claude Code settings, hooks included), `env`, `says` (words put before the job), `sittings` (seconds between
  two sittings), `stack` (a GithubMaster stack) with `without` (pieces left out), or `project` (the project's own
  settings file). Then `gentleGHM.py live <model> --arm "<name>"` runs that arm alone and keeps the others.
- **Run a live model on another model.** `gentleGHM.py live depth --model sonnet --runs 5`, then
  `gentleGHM.py depth --model sonnet`.
- **Add a model.** One file here with `KIND`, `DIAL`, `BET`, `MEANS` and `model(quick) -> dict` (the keys are in
  the docstring of `gentleGHM.py`), and its name in `OFFLINE`. Write `BET` before the first run and do not edit
  it after; a bet that lost is a result.

## What a bet is here

Every model's `BET` was written before its first run (article 5). Lost bets stay as written, and `RESULTS.md`
shows the numbers beside them. The offline models are seeded: the same numbers come out every time, except
`rest`, which replays the last 600 commits and so moves as the repo does.

## What the seven steps found (2026-12-11)

1. **A second pass of skeptics** read `pause`, `breath`, the runner and this file's table, and a second reader
   checked every finding: 31 confirmed, 10 partly, none refuted. What they changed is below.
2. **Bare against the frugal stack, settled.** On the harder job a bare workspace got 17 of 30 runs fully right
   and the frugal stack 27 of 30 (chance 0.008). Quality got 14 of 15 (0.024 against bare), lean 12 of 15 (not
   called). High effort on a bare workspace: 15 of 15.
3. **Which piece of the lean stack does it: none alone.** With one piece left out, the four arms got 7 of 10, 8
   of 11, 6 of 10 and 6 of 10: not told apart from lean or from bare at 10 runs.
4. **A deeper job, which failed to rank anything.** On the four-layer job 38 of 40 runs missed nothing, low effort
   included. Its file states its rules once at the top; whether that header is why was not tested apart.
5. **Sonnet.** On the harder job sonnet missed nothing at low, medium, plain and high effort (5 runs each). The
   effort dial shows on haiku, where the job is at the edge of reach, and not here.
6. **`pace`.** The command above.
7. **The gearbox does not turn.** A hook that rewrites the project's `effortLevel` mid-session changed nothing:
   every later hook was told the starting level, in 24 of 24 sessions, and the thinking did not move.

## The bets, settled (2026-12-11)

21 bets (16 models; `breath` made 4, `pause` 2, `depth` 2), 58 claims: 37 held, 16 lost, 3 half and half, 2 not
settled.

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
| cliff | one step past the window costs several times more | held: 6.1 times, for a session alone on its opening |
| cliff | a batch is cheaper than no cache, dearer than a warm cache | held |
| stride | on noisy ground 0.3 arrives and 0.9 never does | held, because the goal is under the height 0.9 hovers at; with half the noise 0.9 arrives first |
| stride | on clean ground 0.9 arrives about three times sooner | held loosely: 2.5 times (117 against 294) |
| stride | starting long and shortening does well on both | held for the schedule tried (220 and 117); halving every 50 steps takes 1,801 |
| rest | fewer than half the checks | lost: 97%. The 75% first shown counted the edges of a shallow clone as commits |
| effort | low effort costs less than high | held: 2.94 against 4.09, 10 runs each, chance under 0.001 |
| effort | the job still passes | held: 10 of 10 |
| effort | it thinks less | held: 412 thinking tokens against 1,069 |
| effort | not more turns | held: 3.3 requests against 4.7 |
| pause 1 | a pause before every tool call changes the seconds and nothing else | held as written (inside the noise: 3.26 against 2.99, chance 0.111 at 5 runs a side); not shown that there is no difference |
| pause 1 | two sittings cost more than one go | half: 7.7 against 3.0 (chance 0.008; the 13.2 first shown counted the first sitting twice). But the two-sittings job also writes notes: its first sitting alone cost 5.5 and its second 2.2, so this is not the price of the split |
| pause 1 | a silence of 6 minutes costs the same as 1 minute | held: 7.9 against 7.7 (0.72); the first request after either silence read 98% of its context from the cache |
| pause 1 | after 65 minutes the second sitting costs clearly more | not settled: both runs were cut short by the weekly limit |
| pause 2 | with a 5-minute cache, 6 minutes later the second sitting reads almost nothing from the cache | lost: it read 23,531 tokens, about 70% of the context |
| pause 2 | and writes the whole context again | lost: it wrote about 9,600, about 30% |
| pause 2 | and the job costs clearly more | not settled: 10.2 against 8.1 is mostly a cold start before the silence; the second sittings alone, 3.0 against 2.5, are not told apart (0.32) |
| cap | the capped session makes more turns | held: 7.0 requests against 3.6 |
| cap | and costs more | held: 5.10 against 3.19, chance 0.008, on the second design of the arm |
| breath 1 | hurry, plain and breath come out the same | lost for the card it was written about: the first card 4.70 against hurry 2.86 (0.008) and plain 3.14 (under 0.001). The card as it stands is not told apart from plain (0.23) or, over the three pairs, from hurry (0.024) |
| breath 2 | the card as it stands costs less than the first card | held: 3.39 against 4.70, chance 0.008 |
| breath 2 | and does not beat plain | held: 3.39 against 3.14 |
| breath 2 | no words about pace make this job cheaper | held as far as shown: hurry is 9% under plain (0.086) and burst 4% under, neither called |
| breath 3 | burst by words takes about 4 turns against 6 | lost: 6.0 against 6.3 by the CLI's count; 3.0 round trips against 3.4 |
| breath 3 | and costs less than plain | lost: 3.03 against 3.14, not called (0.60) |
| breath 3 | with low effort it is the cheapest arm | lost: hurry is lower (2.86 against 2.94) |
| breath 3 | at least 25% under plain | lost: 6% under |
| breath 4 | with the burst tool a session takes 3 to 4 turns | half: 3.6 by the CLI's count, but 3.6 round trips against plain's 3.4. Plain already did its edits and check in one request |
| breath 4 | with the same passes | held: 5 of 5 |
| breath 4 | and costs at least 30% less than plain | lost: 33% more (4.18 against 3.14, under 0.001) |
| depth 1 | low effort misses at least twice as many unseen checks as xhigh, and xhigh fewer than 3 | held: 1.47 against 0 |
| depth 1 | no stack changes the depth: each within one check of bare | lost in what it meant: frugal got 27 of 30 runs fully right against bare's 17 of 30 (0.008). By the letter the means are within one check (bare 0.87, frugal 0.20, lean 0.40, quality 0.13) |
| depth 1 | no arm gets every run fully right | lost: high effort did, 15 of 15, and xhigh, 5 of 5 |
| depth 2 | no single piece of the lean stack carries the depth | held: no arm with a piece left out stands apart (7 of 10, 8 of 11, 6 of 10, 6 of 10) |
| depth 2 | with any one piece left out, at least 8 of 10 runs are fully right | lost for three of the four. Lean itself is 12 of 15 with more runs, not the 5 of 5 the bet started from |
| layers | effort orders the arms | lost: xhigh, high, medium and low each missed nothing, 5 of 5 |
| layers | the header's rules are the layer most missed in every arm | lost: 38 of 40 runs missed nothing |
| layers | even xhigh misses a header rule in most runs | lost: none |
| layers | no stack helps with the header rules: each within one check of bare | held, with nothing to help: bare 0.4, frugal 0, quality 0, lean 1.2 |
| gear | after the rewrite, the level the hooks are told stays what it was | held: 24 of 24 sessions |
| gear | thinking after the rewrite is the same as in the session left high | held: 765 against 1,042, not told apart (0.44) |

## What the skeptics changed

Eleven models were read by a skeptic each on 2026-12-10, and `pause`, `breath`, the runner and this file's
table on 2026-12-11, where a second reader then tried to refute each finding. I checked each one again before
changing anything. What moved:

- **The verdict rule** called a difference 1 time in 10, not 1 in 20: it tested each direction apart. It now
  counts both. It also called cost between arms that had not done the job, and that is now refused.
- **`pause`: every two-sittings figure was double.** A resumed session reports the whole session so far, and the
  first sitting was added to it again. 13.2 became 7.7. The rows were rebuilt from the transcripts.
- **"Turns" was not round trips.** The CLI's count is tool calls plus one. Pages now show requests, counted from
  the transcripts. The first breath card made 6.8 round trips against 3.0, not "9.6 turns against 6".
- **Runs were replaced without a word, and are back.** 15 runs of `effort` (its first run) and 10 of `plain` in
  `breath` had been overwritten by reruns of the same arm. The 20 that an earlier commit held were put back from
  it; 5 never committed were rebuilt from their transcripts and are marked so.
- **`breath`'s headline no longer stands.** Hurry against the calm card (0.024) was one of three pairs the bet
  names and is not called over the three. The reason given for building the burst tool was false: sessions
  already put their edits and the check in one request.
- **`rest`** lost most of its result: 16 of the 600 commits were the edges of a shallow clone and showed the whole
  tree as changed. Without them the saving is 3%, not 25%; among the files changed more than once it is 18%.
- **`cool`** gained one: dealt pair by pair, slow cooling beats the single quench on every set of towns. Against
  a quench restarted 8 times it is not called (8 of 12).
- **`crowd`**: waiting longer without the random share sends exactly as many requests (2,100) and takes 959
  ticks. The saving is the spread, not the wait.
- **`sip`**: one hurried string was a straw man. The headline went from -80% to -70%.
- **`stride`**: the long stride loses only because the goal sits under the height it hovers at.
- **The easy job's grading** let three wrong mends through. Stronger checks were added. Of the 152 mending
  sessions with transcripts, I replayed the 138 that edited with the Edit tool against them and all pass; a
  second-pass reader replayed the other 14, which edited by a command, and reports that all pass.
- **`burst.py`** had seven faults (a file named two ways lost an edit; a failed write left files half changed;
  and five smaller ones). Fixed and tested; no kept session met one.
- **The runner** lost readings in four ways (a misspelt `--arm`, a rerun that was all cut short, a session that
  raised, an arm since renamed). Fixed and tested.
- Words: `MEANS`, `price` and `edge` on most models now say what the run showed and no more.

Not done, and not in the readings:

- `depth`, `layers` and `gear` have not been read by a skeptic.
- The 65-minute sitting has no valid reading. Its two rows hold the mark alone: the figures of the two first
  sittings that ran (3.58 and 4.02) were not kept.
- Runs that are in no reading: `cap`'s first design (a Read cap alone, which measured nothing), 5 runs of
  `effort` with max asked through the settings file (it ran like the default), and the one-run pilots.
- A lone session's silence past a 5-minute cache was not measured: other sessions kept the shared opening alive.
- Whether a header that states a file's rules is what lifted low effort on the four-layer job.
