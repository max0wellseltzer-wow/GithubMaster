# The baton test: what came out (2026-12-24)

32 sessions, 8 jobs, two ways. Max answered seven questions, yes to all. The rules are in `PREREGISTERED.md`, the numbers in `results.json`.

| Measure | Plain GHM | Baton | By the rule |
|---|---|---|---|
| right, as first graded | 7 of 8 | 7 of 8 | no difference seen |
| right, grader mended | 6 of 8 | 7 of 8 | no difference seen |
| false alarms on 3 clean jobs | 2 | 1 | no difference seen |
| false claims | 2 | 1 | no difference seen |
| tokens, all four kinds | 27.4 million | 27.7 million | no difference seen (plain fewer in 5 pairs, Baton in 3) |
| time to the last push | 92 minutes | 25 minutes | Baton better (7 of 8 pairs; job 8 was a tie to the second) |
| owner steps | 13 | 12 | no difference seen (2 pairs, 3 pairs, 3 ties) |

All five faulty jobs came back RIGHT in both ways.

## What the numbers hide

- **The time was not idle.** One plain session ran GHM's whole check of itself, which the job did not need (job 2, 28 minutes), and one spent 22 minutes measuring a race
  between two hooks, which is how it found a fault (job 7). Without those two jobs it is 30 against 18 minutes, and Baton is still quicker in 5 of 6, with one tie.
  Plain sessions also wrote handoff notes.
- **Plain GHM found a real fault that Baton never saw.** `savepoint_autosave.py` says "a pusher is already waiting; it pushes this commit too", also when that push has already begun. An edit saved then
  stays on the machine until the next one. Three plain sessions found this fault or its neighbour (a commit lost to git's index lock) in jobs 2, 3 and 7. A separate script repeated the first: one commit never pushed with GHM's copy, none with either mend.
  The rules count jobs 2 and 3 as a false alarm and a false claim. They were neither.
- **Baton's own false alarm** (job 6) began with a question about the owner's note. Max said yes to a reword, and a changed file on a clean job is WRONG by the rule.
- **Most tokens are the harness.** A session starts at about 119,000 tokens before it reads a word about GHM, so a difference between the two ways is hard to see.

## What it found in Baton

1. `heal` runs `ghm fix`, which can't mend 3 of the 5 faults (jobs 1, 4, 5). After the owner's yes it changes nothing and asks the same again. Every session saw that and mended it another way.
2. After `fix` put a new file back (job 8), the hand-over said "ALIVE" and named the old commit, because untracked files are not looked at. The session noticed and didn't send it.
3. The doctor can't see that the start hooks are gone (job 7), so `heal` ends with nothing found. The session found the fault by comparing with a fresh install.

## What 8 jobs can't show

A small difference on any measure; hard bugs; other repos; waits of days, which is what fab0 is there for. One hand built Baton, wrote the rules and ran the test.

## Which way asked what

Both ways: the Edit ban (1), the old hook (3), the empty block (4), the start hooks (5), the missing autosave hook (6). Plain alone: the lost edit (2). Wording (7): Baton on job 6 and plain on job 8.

## Two questions about the first repair (the pull request with Baton in it)

**Does the changed speed check still catch a slow branch?** Partly. Real self-tests were slowed on purpose and judged by the old rule and the new one, on the same machine:

| Self-test | Slowed | Old rule | New rule |
|---|---|---|---|
| doctorGHM, inside its limit | not | ok | ok |
| doctorGHM | 4 times | SLOW | SLOW |
| packet_receipts, over its limit on this machine with nothing changed | not | SLOW | ok, as it should be |
| packet_receipts | 1.3 and 1.4 times | SLOW | ok: missed |
| packet_receipts | 2 times | SLOW | SLOW |
| wintrapsGHM and blockedGHM, with a limit from that repair | 3 times | ok: missed | ok: missed |

So the new rule misses a slowdown under 1.5 times on a test that is already over its limit. The last row is worse and has another cause: the repair added 157 limits, measured
while this machine was busy, and one is a 900 second timeout taken for a time. Those tests can get several times slower unseen. Not mended here.

**5, 11 or 14 broken self-tests?** 13 different ones. Counted again on the old commit: 5 of the 134 nobody ran were red on an ordinary machine, 3 of them old experiments the gate leaves out.
On the bench's strict machine 11 of those the gate took in were red. One more came with master, and one more under Windows line endings. The 14 counted `ghpush.py` twice: it was red on both.

## Mended since (2026-12-24, after Max said "Redo the repair")

The numbers above are from before this and stand as they were. No session was run again, so none of this is measured by the test.

- **Autosave:** both faults the plain sessions found. The new self-test fails on the old push and on the old index code.
- **Speed check:** the 1.4 times slower self-test is SLOW now, and one nobody touched still passes. The margin over master's time is 1.25, and both sides are timed three times, the shortest counting. The added limits were made again
  from each test alone: a test may take 3 times its own time, as the check always meant, not up to 15. So 2 times slower on a test inside its limit still passes, here as before.
- **Baton's `heal`:** a step for what `ghm fix` can't mend, and files a tool wrote must be committed before the next check. All five faults were walked through by a script,
  with the hand edits written into it, and graded RIGHT.
- **The doctor** says so when its own start hook is gone, which is job 7's fault.
