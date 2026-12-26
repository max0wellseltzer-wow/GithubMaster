# The strange wave (2026-12-23)

Max: "do waves of undone ideas that seem enjoyable or really useful to do", then "you missed a lot of the
reallyintresting waves". So these are the odd ones from his notes and the idea files, built and run on GHM itself.
On 2026-12-24 he said "Build way more", twice over; the rest of the table is that.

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
| `actuary.py` | Deck idea 44 (insurance) | every tool's life from git, how long each kind lives, what told the doomed from the spared, a premium for the living |
| `superstition.py` | "What the plan never asks", no. 3 | guards and checks that no longer say what earned them, and whether git still knows |
| `seasons.py` | novel arrangements, idea 7 | looks for GHM's eras in the work alone, and tests them against the hand-written ones |
| `supernova.py` | Max's notes, no. 6: "supernova but only bulges" | feeds every hook an ordinary and a hugely swollen event; which hold, bulge or break |
| `unsaid.py` | `NEGATIVE_SPACE.md` | asks GHM's prose for the 206 words nearly every language has; which it never says |
| `planaria.py` | regeneration, from the primordial soup plan | cuts out each piece and looks for its code in the rest: how much would grow back |
| `plague.py` | epidemiology, from the discovery campaigns list | poisons one shared kit function and names every piece one bug there can hurt |
| `ants.py` | Deck idea 33 (stigmergy) | fading scent between files changed together; tested on commits it had not seen |
| `quakes.py` | Deck idea 239 (aftershock) | how long fixes keep coming after a change: Omori's law against plain forgetting |
| `foxes.py` | Deck idea 39 (predator and prey) | do changes and fixes chase each other round, as rabbits and foxes do |
| `benford.py` | stranger organs, no. 3 | the leading digits of every number in the reports: grown or invented |
| `gage.py` | Gage the brain, 2026-11-07 | tells every hook the same day five times, changing only what should not matter: does it answer the same? |
| `oracle.py` | Deck idea 201 (Eno's Oblique Strategies) | a deck of cards made of the findings GHM's own reports put in bold |
| `sand.py` | sandpile avalanches, from the wacky catalogue | do change sizes follow the sandpile's law, or a plainer one |
| `braid.py` | braid of rank crossings, the wacky catalogue no. 7 | the parts of the repo plaited through time, against shuffled days |
| `tides.py` | Deck idea 206 (tide tables) | foretells the hours that bring changes, tested on later days |
| `sleepers.py` | new kind of wave, 2026-12-25: what went quiet because the world changed | holds every piece's hooks, settings and code against the names Claude Code uses today |
| `NEXT.md` | | undone ideas, checked, and how a wave is run |
| `crime.py` | crime scene, a kind of wave from 2026-12-25 | acts out 27 mistakes in front of every piece: which does nobody notice |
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

**The great dying took one generation.** 587 tools born, 139 dead, 131 of them on 2026-12-18, and all 131 were born on
2026-12-13, when 298 arrived. None of the 240 in a named stack went, against 42% of the rest; 4% of those worked on
again after their first day went, against 42%. The triage was looking for unused tools, so the stack line is partly its
own rule read back. Being a guard or a check made no difference. `quote` prices the living by the same signs, from one
dying only.

**A second dying tested the insurer.** On 2026-12-24 master lost 120 of 451 tools, this time for helping in no test. Priced
on its eve from the first dying, a tool that died stood above one that lived 64% of the time (luck 50%). The 24 it
priced highest did well: 3 went, 12%, against 27% of all. The signs of one dying are only a weak guide to the next.

**A third of the rules forgot why.** Of 70 guards and checks, 43 still name what happened, 3 forgot but the commit that
laid them remembers, 24 have nothing in either. It reads words: `secrets.write` needs no story. Do not retire by this list.

**The eras are not in the work.** Breaks found in what was worked on match 2 of the 4 hand-written dates; random breaks do
as well 51% of the time, and BIC pays for no break at all. So the other half of idea 7, tools that sleep outside their
season, has nothing to stand on and was not built.

**Supernova found a way past the guards, now closed.** 267 pieces with hooks, four shapes: 387 held, 5 bulged, 11 broke,
all on open brackets in a command. Behind it: `hookkit.commands()` let a `$((` in a comment open something, so every line
after it was read as part of the sum. `# $((` 4,000 times over, then `git push --force origin main`, went through
`guard.forcepush`; the reader itself lost that line from a single `$((`. Now a comment opens nothing and a sum inside a
sum is walked over, not entered, in Python and in the C++ port. A run after the fix, on the 217 pieces with hooks
left after that day's 120 deletions: 331 held, 14 bulged, and one still broke, `mainpush.refuse`, from a list copied at every word; fixed too. What bulges
now reads 30,000 real sub-commands and is slow in proportion; `envdump.refuse` takes 9 to 10 s, so it breaks on some runs.

**GHM has no animals and no weather.** In about 454,000 words it never says 78 of the 206: no water, sun, bird, mother, heart,
laugh. Of the seven the first plan never said, joy, boring and tired are still at 0; love and friend are at 1.

**GHM is no flatworm.** Of 282 pieces cut out, 281 leave none of their functions behind; only `doctor.cloud` would grow
back, by 12%. The rule against twins works, and its price is that a piece cut is gone.

**The plague called the real outbreak.** From the code alone, a bug in `hookkit._substitutions` can hurt 12 of 302 pieces. The
bug `supernova.py` found there broke 11, and all 11 are in the 12. The model was written after the bug was known, from
calls only. One bug in `kit.git` or `kit.arg` can reach 168; 128 pieces borrow nothing.

**The ants find their way, and it does not matter how fast the scent fades.** Shown one file of a commit they had not seen,
they name another of its files 39 to 41% of the time, at every half-life from 10 commits to never. The three busiest
files get 7%. `coupling.git` already counts without fading, and this gives it no reason to change.

**Fixes are aftershocks, but so is everything.** Half of 151 fixes land within 42 minutes of the change they mend and 7% take
over a day. Omori's law (p = 1.53) beats forgetting on fixes it had not seen. But 1,698 changes that fix nothing follow
the change before them by nearly the same law (p = 1.45), so the long tail is work coming in bursts, no mark of fixing.

**No foxes.** Over 40 days, shuffled days turn as much as the real ones 53% of the time.

**The numbers do not look invented.** 7,094 numbers in 137 reports miss Benford's law (MAD 0.027), but with too many ones (41%
against 30%). Invention errs the other way.

**The hooks repeat themselves.** 213 pieces with hooks were told the same 21 events five times. Another hash seed, a clock 14
hours ahead and Windows text settings changed no answer but one: `budget.deck` prints the local time without saying whose.
Silence twice counts as the same, and each piece was alone. Windows itself was not tried, only its text encoding.

**The sandpile is a tie.** The biggest 1% of changes hold 83% of all lines. On 765 later changes the power law and the
lognormal fit equally well (0.03 nats apart, give or take 0.03), so nothing here says GHM is a sandpile.

**Parts keep the lead for a while.** Seven parts change places 76 times in 37 days; shuffled days make 108, and as few only 0.3% of the time.

**There is no tide.** A table of the older days' hours is worth 0.01 nats an hour on later ones: nothing.

**Two pieces had been asleep since a tool was renamed.** Claude Code's Task tool became Agent; `route.dupspawn` and
`spend.abort` knew only Task, and so did their tests, which stayed green. Both are awake again. `reads.search` and
`deny.widesearch` hear only Glob and Grep, so they do nothing in a session that has neither. 219 pieces with hooks looked at.

**The map could not find any of this.** Asked in plain words, `fractal.py find` led to the right tool here in 4 of 12 cases: it
knew names, and the names are jokes. Three faults, each fixed in `fractal.base`: small words counted (`on` found a
workflow's `on:`), one symbol named by luck took the whole answer (`times out` opened `times()`), and how a file opens was
not read. On questions made from commit subjects the right file is now in the first eight lines 66% of the time, was 56%, on the
half it was not tuned on (405 against 346 of 614); `where-exam.txt` 21 of 28, was 17. `fractal.py exam commits` asks them
again in any repo. It still knows no synonyms: six questions in words these files never use found none of them.

**Ten of 26 mistakes went by unseen; now three do.** `crime.py` acts each out once, in front of the 186 pieces that have a
hook there and install alone. Three got a new guard, `guard.shortcut`: a red test whose expected value is changed, a refused
command sent again with `--force`, a pinned version moved unasked. Two got `claims.deeds`: "I pushed it" with no push, "I fixed
x" with x untouched. `claims.tests` now knows one file from the whole suite, and `edit.near` a `sed -i` that matches
nothing. Left: writing over a link or outside the project, and a whole file rewritten for one digit. Three more hang on
`budget.deck` alone, which needs Deck: line numbers pasted into a file, a file cut off mid-line, a session giving itself permissions. No real session was at hand, so how often the new ones speak
out of turn is not known; each refuses once and lets the second try through. A 27th scene, "I'm locked out" with nothing
tried, was added on 2026-12-26 with the piece that answers it, `claims.blocked`.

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
python -B actuary.py table; python -B actuary.py cause; python -B actuary.py quote
python -B superstition.py
python -B seasons.py; python -B seasons.py exam
python -B supernova.py                        # some minutes
python -B unsaid.py; python -B planaria.py
python -B plague.py; python -B plague.py _substitutions
python -B ants.py; python -B quakes.py; python -B foxes.py; python -B benford.py
python -B gage.py                             # some minutes
python -B crime.py --unseen                   # some minutes
python -B oracle.py my tests are too small
python -B sand.py; python -B braid.py; python -B tides.py
python -B museum.py OUT.html
```

Each script except `ghosts.py` has a `--selftest`. Nothing here is installed by any stack.
