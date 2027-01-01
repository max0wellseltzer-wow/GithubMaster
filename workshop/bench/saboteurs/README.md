# Saboteurs: what GHM's tests do not see, 2026-12-26

Max, 2026-12-26: "build the saboteurs", and "we need to do most our work in rock solid clean, hardened ... code".

"The smaller GHM is just as good" rests on its tests. So the tests were tested: real code that was once broken, taken from
what 116 repairs of PR 562 took out, was put back one fault at a time into a copy of the smaller GHM (its commit
9463f039, level with master 021713d09), and its own tests were run. No model, no tokens.

    python -B workshop/bench/saboteurGHM.py run --tree <a checkout>      plant all, about 10 minutes on 4 cores
    python -B workshop/bench/saboteurGHM.py run nap.links                one piece, seconds
    python -B workshop/bench/saboteurGHM.py show 06d46819b:nap_links.py:1
    python -B workshop/bench/saboteurGHM.py prove                        the 29 reproducers in proofs.py
    python -B workshop/bench/blindGHM.py all                             the five new checks, about a minute

It needs the whole git history and Linux (each saboteur runs locked in: no network, disk read-only, its own HOME).
After a new round of repairs: `--range A..B` plants those. A new line in `proofs.py` is what turns "missed" into "damage".

## The numbers

| | whole broken versions | single faults | all |
|---|---|---|---|
| planted | 91 | 238 | 329 |
| caught | 89 | 195 | 284 |
| of those, only because the old code no longer fits today's tests (a crash) | 18 | 56 | 74 |
| missed | 2 | 43 | 45 |
| missed, and shown to do harm by a reproducer | 1 | 21 | **22** |

Left out before planting: 9 files whose piece the smaller GHM does not have, 48 that a later change has overwritten, 113
that changed words only. The other 23 misses change wording, an unused import, or something no reproducer was found for.
Three of the 22 (`nap_stale.py:1`, `blindspot.py:1`, `mcpgate.py:3`) are cuts that never stood alone in history: the hole
they show (nothing runs that command) is real, the fault itself is made.

## What the tests miss, the dearest first

| | Piece | Damage nobody would have noticed | Saboteur |
|---|---|---|---|
| 1 | watch.retro, watch.todos, watch.reverts | in a partial clone git fetches every old file, one by one | `fa9838488:watch_retro.py:0`, `a13aed946:watch_todos.py:0`, `37c3bc8d8:watch_reverts.py:1` |
| 2 | trim.jsonkeys | an answer cut inside an emoji ends the hook, so the whole of it is read | `194d9fe05:trim_jsonkeys.py:2` |
| 3 | spend.abort | the owner's limit on helpers is never reached when the tool is called Task | `69f71caa4:spend_abort.py:1` |
| 4 | lift.numbers | a plain answer is sent back because of a command run for an earlier message | `d7677a535:lift_numbers.py:2` |
| 5 | pharmacist.base | for a project with its own .venv it hands out `pip install`, which changes another Python | `937794af9:pharmacistGHM.py:3` |
| 6 | nap.links | links that work (`My%20File.md`, `/top.md`, `[[notes/plan]]`) are told as dead | `06d46819b:nap_links.py:1`, `:3` |
| 7 | recall.blindspot, nap.stale, tools.mcpgate, budget.price | the command the owner is offered ends in an error or a refusal | `c8cc3723e:blindspot.py:1`, `9380e0df7:nap_stale.py:1`, `23733d0c8:tools_mcpgate.py:3`, `46f9d3333:price_tag.py:1` |
| 8 | assay.order | a test whose setup breaks when the order is turned round is not named | `46024f7d0:assay_order.py:2` |
| 9 | guard.running | a process that has ended counts as running, so stopping it is refused | `3391b2540:guard_running.py:3` |
| 10 | budget.meter | its price files stand in git status as new work | `380ddd478:budget_meter.py:1` |
| 11 | compact.lossdiff | 1,234,567 is told as lost in splinters | `fc0f748b1:compact_lossdiff.py:1` |
| 12 | pharmacist.base | one package with damaged metadata ends the whole check | `937794af9:pharmacistGHM.py:2` |
| 13 | watch.reverts, watch.retro, page.cta | an answer that sounds sure when half the history is not there; a wrong count | `37c3bc8d8:watch_reverts.py:2`, `fa9838488:watch_retro.py:1`, `e48aa6828:page_cta.py:4` |

The 43 single faults were then planted together, one a file, and the whole of the gate's selftests, `checkup`, `surface`, `noargs`, `blocks`,
`strain` and the two duplicate checks were run on them: `strain` caught one more (`69f71caa4:install.py:0`, and with it the
whole version of that repair), which does no shown harm. None of the 22 was seen. The `speed` and `start` proofs were left out.

## Is the smaller GHM just as good?

For the pieces both versions have, yes, and not because of the tests. The 122 files planted here are the same bytes in both. 301
installers are in both, 53 files of `loadout/` were rewritten for the smaller one, and each installer was run on a fresh project from both
versions: 278 put down exactly the same files, and 23 refused in both the same way (a tool or another piece was missing). A
control with one changed script was seen. So the 22 blind spots are blind spots of both versions.

Not proven: those 23 installers, Windows and macOS, whether anyone misses the pieces that were left out, and what comes back
off the shelf, which only its own selftest looks at.

## A test that nothing ran

Ten more saboteurs, all in installers, were caught by one test only: `moments.base`'s installer, which installs all 127 pieces and
compares the result. **GHM's own gate never ran it.** `benchGHM --selftests` runs a file for its `def selftest(`, and this one
kept its test under `if "--selftest"` (so did `trim.diff`, `trim.quiet` and `trim.shell`). Nine of the ten were planted
again under everything the gate does run: it saw one. Five of the ten are shown to do harm. On master 5f1ef7cb3
that test was failing, with CI green: the table of moments no longer matched `guard.running`'s installer. #648 found the same
hole on its own and closed it for `moments.base`; the other three got their `def selftest(` here, and `blindGHM.py` names the
next such file (`unheard`).

## Five checks for five kinds of hole (`blindGHM.py`)

`asked` runs every command a request row runs. `thin` gives every piece a partial clone. `damaged` gives it half an emoji and
broken files. `honest` gives it a day of good work. `same` changes only what must not matter. One check asks every piece, so
none is written for one piece.

A third of the pieces was held back, and the checks were frozen (sha256 4fd07dbf...) before anything there was run or read.

| | harmful misses | found by the five checks |
|---|---|---|
| pieces the checks were written from | 14 | 8 |
| pieces nobody had looked at | 8 | 2 |

So they close kinds of hole, not most holes: one kind they were not written for goes past them.

**They also found seven real faults in GHM as it stood**, all mended with them: `decide.feedback`, `decide.voice`,
`route.dupspawn`, `trim.ansi` and `trim.rare` ended at half an emoji (what an answer cut to length ends in), and
`recall.diffnote` and `recall.pinned` at a link to a note that is gone. hookkit swallows such an error, so the piece just does
nothing. Two more things seen, not mended here:

- `cut.ask` and `guard.running` let a command through that they refuse when the git folder cannot be written (their state
  cannot be saved, the error is swallowed). Seen when the test room was read-only.
- `verifyGHM`'s `start` proof says ok where rtk and graphify are not installed, though 17 of the 18 presets it is to measure
  could not be applied.

## The sealed guess, written before the first run

| | guessed | was |
|---|---|---|
| whole versions missed | 3 | 2 |
| single faults missed | 70 | 43 |
| of those harmful | 35 | 21 |
| catches only another piece's test made | 5 or fewer | 10, all by `moments.base`'s installer test, and 1 by `strain` |
| unseen harmful misses the new checks find | 30% | 25% (2 of 8) |
| where the harmful misses sit | installers, then pieces that remember between sessions, git history, hand-run commands | git history (5) and hand-run commands (5) first; installers none |

Too gloomy on how much gets through, and wrong about installers: installing all 127 pieces at once and
comparing the result is why none of them hides a fault.

## Breaking the breaker

`saboteurGHM.py --selftest deep` breaks the script itself in 17 ways (it plants nothing, finds no tests, takes a failure for a
pass, lets the network in...) and each must be noticed. The first time two were not: a copy that kept its saboteur, and a
locked room that could not start. A hostile saboteur in a made-up repo tries to overwrite the real files, kill the script,
call out and leave a process behind. In real use the script voided its own first run, because one guard's test failed with
nothing planted: that is how the read-only finding above came up. Its room was once kinder than the gate's too: with a plain
temp folder it called two faults missed that the gate, which hands out a folder with a space behind a link, does see.
