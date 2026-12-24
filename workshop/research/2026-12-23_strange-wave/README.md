# The strange wave (2026-12-23)

Max: "do waves of undone ideas that seem enjoyable or really useful to do", then "you missed a lot of the
reallyintresting waves". So these are the odd ones from his notes and the idea files, built and run on GHM itself.

| file | the undone idea | what it does |
|---|---|---|
| `dream.py` | "a partitioned subconscious", censored dreamlike messages | 135 deleted pieces speak through a censor; `wake` says who spoke and how to bring them back |
| `hollows.py` | lexicon ideas 108 (HOLLOW miner) and 69 (random control) | finds empty places between two pieces, and tests on past days whether they say what is built next |
| `strata.py` | PR 493's Strata | dates every line of a file and shows which layers survived |
| `museum.py`, `page.html` | PR 493's Session score, and word chimeras (`^/`) | one page to play with: the dream, the history as music, the rock, two pieces fused |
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

## Run it

The past must be here first: `git fetch --unshallow origin`.

```
python -B dream.py sessions that read less      # then: python -B dream.py wake sessions that read less
python -B dream.py curve
python -B hollows.py map; python -B hollows.py prophecy
python -B strata.py README.md
python -B museum.py OUT.html
```

Each script except `ghosts.py` has a `--selftest`. Nothing here is installed by any stack.
