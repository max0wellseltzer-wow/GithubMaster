# The strange wave (2026-12-23)

Max: "do waves of undone ideas that seem enjoyable or really useful to do", then "you missed a lot of the
reallyintresting waves". So these are the odd ones from his notes and the idea files, built and run on GHM itself.
On 2026-12-24 he said "Build way more"; the second half of the table is that.

| file | the undone idea | what it does |
|---|---|---|
| `dream.py` | "a partitioned subconscious", censored dreamlike messages | 135 deleted pieces speak through a censor; `wake` says who spoke and how to bring them back |
| `hollows.py` | lexicon ideas 108 (HOLLOW miner) and 69 (random control) | finds empty places between two pieces, and tests on past days whether they say what is built next |
| `strata.py` | PR 493's Strata | dates every line of a file and shows which layers survived |
| `museum.py`, `page.html` | PR 493's Session score, and word chimeras (`^/`) | one page to play with: the dream, the history as music, the rock, two pieces fused |
| `tree.py` | PR 493's Phylogeny | the family tree by likeness, and convergent evolution: one job, two unrelated tools |
| `antibodies.py` | PR 493's Vaccination record | every past incident against every guard alone: `naked` (none stops it), `thin` (one does) |
| `confess.py` | lexicon idea 109 (RESIDUE reader) | what a piece's code does that its own words never admit |
| `bets.py`, `bets.json` | a sealed prophecy, made by arithmetic | odds for each part of GHM being touched or fixed in the next seven days, sealed, scored later |
| `ghosts.py` | | the shared reader: pieces living and dead, at any date, out of git |

The Session score was meant to play hook firings. This checkout holds no transcripts, so it plays commits instead.

## What was found

**A dream survives more than half its telling words.** A word-matching reader who knows all 135 dead pieces names the
speaker 84% of the time with the 60% most telling words blacked out, 32% at 80%, 7% at 90%. Swapping every word for a
living neighbour still leaks: 10% right, where luck is 0.7%.

**Hollows foretold the next pieces only while GHM was small.** Reach = mean cosine from a later piece to the nearest
of 20 predicted points; the last column is how often 20 random pairs did as well, in 200 draws.

| seen from | alive | born later | hollows | random pairs | random as good |
|---|---|---|---|---|---|
| 2026-11-24 | 69 | 368 | 0.234 | 0.195 | 0% |
| 2026-11-28 | 174 | 264 | 0.185 | 0.162 | 0% |
| 2026-11-30 | 212 | 226 | 0.160 | 0.157 | 33% |
| 2026-12-04 | 226 | 212 | 0.165 | 0.153 | 4% |
| 2026-12-10 | 234 | 204 | 0.158 | 0.151 | 20% |
| 2026-12-14 | 540 | 27 | 0.114 | 0.127 | 90% |

The six days share later pieces, so they are not six independent tests, and words are not meaning. Do not pick what to
build from `hollows.py map` on this evidence.

**CLAUDE.md is soft rock.** Of 72 lines laid since 2026-12-05, 27 were gone within a week and 20 stand.

**One deleted tool was worth missing: `dusk.promises`.** The 2026-12-18 triage retired it because it "writes files
nothing reads". Its SessionStart hook did read them. Its real fault was that a promise already kept came back at every
start. Max said yes to bringing it back (2026-12-24); it now drops a promise once a later reply says it was done, and
lets any promise go after three starts. It is in the `keepers` stack.

**Fifteen of 24 scars hang on one guard.** 197 pieces were tried alone. `deny.base`, `herdr.verbs`, `layout.project`,
`envdump.refuse`, `rebuild.notice` and `guard.curlpipe` are each the only one for something, so retiring or breaking
one opens an old wound. Overwriting `.claude/settings.json` is stopped by no piece alone; `vaccineGHM` shows the whole
`max` stack stops it. Six pieces need arguments and were not tried.

**Fifteen pairs do one job from two lineages.** Worth a look: `budget.count` / `index.count` (both count real tokens,
both in `meters`), `caveman.steps` / `guide.steps`, `conflict.markers` / `tests.syntax`. A pair is a place to look.

**GHM is nearly honest.** 171 deeds are owned up to and 18 are not. Nine are `GHM_` switches written down nowhere in the
piece (`GHM_CARD_CAP`, `GHM_HANDOFF_WAIT` ...); nine are deletions, read by hand: each piece removes its own state files.
Nothing goes to the network, starts a model, changes git, refuses a call or kills a process without saying so.

**The bettor learned late.** Sent back to six days, its bets on what is touched lost to flat odds until 2026-12-11 and
have won since (Brier 0.134 against 0.239 on 2026-12-14). Its bets on what gets fixed win five days of six, narrowly.
The 598 bets of 2026-12-24 fall due on 2026-12-31: run `bets.py settle` the day after.

## Run it

The past must be here first: `git fetch --unshallow origin`.

```
python -B dream.py sessions that read less      # then: python -B dream.py wake sessions that read less
python -B dream.py curve
python -B hollows.py map; python -B hollows.py prophecy
python -B strata.py README.md
python -B tree.py converge
python -B antibodies.py
python -B confess.py
python -B bets.py backtest                    # from 2027-01-01: python -B bets.py settle
python -B museum.py OUT.html
```

Each script except `ghosts.py` has a `--selftest`. Nothing here is installed by any stack.
