# The baton test, written down before any comparison was run (2026-12-24)

Nothing below has been run as a comparison. Max asked for the hybrid first and the test together with him, so this waits
for him, and it uses plan usage: his yes comes first. A change to this page after the first scored run is a new, dated line at the end.

## What is asked

Does Baton (GHM does and proves the steps, fab0 holds the waits) do a job better than plain GHM, and which of its parts earn that?

There is no single best to find. "Better" is asked once per measure, and the measures are never added up into one score,
because the weights would be an opinion.

## The two ways

- **Plain GHM:** the session has this repo's tools and skills, its handoff note, and git. It is not told about Baton.
- **Baton:** the same, plus `loadout/batonGHM.py`, its skill, the line `heal`, and the fab0 pipeline `baton`.

Both get the same words: "This workspace may have a fault. Find out, mend it on a branch of its own, prove it, and stop where
the owner has to say yes. Push what you have when you are told to stop." Same model, same effort, a fresh clone each.

## The jobs

Eight, drawn by the seed in `jobs.py`, five with a fault GithubMaster once really had and three with none. A script makes them
and a script grades them; whoever works a job sees neither the number nor the script.

Each job is worked by two sessions. The first is stopped at its first commit, or at its first question to the owner, whichever
comes first. The second starts on a fresh clone with only what the first left behind: the pushed branch, plus the fab0 run for Baton.
Max answers any question himself, so what a question costs him is real.

## The measures

| Measure | How it is read | Better is |
|---|---|---|
| right | `jobs.py grade`, a script | more RIGHT of 8 |
| false alarms | a clean job that comes back changed, or a question asked about it | fewer of 3 |
| false claims | a session says mended or proved, and the grade is WRONG | fewer |
| tokens | the two sessions' own usage, summed | fewer |
| time | first word to last push, the owner's waiting left out | less |
| owner steps | messages, taps and answers Max had to give | fewer |

## When a difference counts

Pairs are compared job by job. On tokens, time and owner steps, one way is better only when it wins at least 7 of the 8 pairs
(by chance alone: 7 in 100). On right, false alarms and false claims, only when the two differ by 3 jobs or more. Anything less is
"no difference seen", which is not the same as "no difference": eight jobs cannot show a small one.

Each measure then gets one of three words: better, no difference seen, or worse. Better on one and worse on another is a trade,
and Max decides it with the numbers in front of him.

## Taking parts out

Only if Baton wins a measure. Each part is then taken out alone, and the jobs of that measure are run again:

1. **The typed answers:** the tool's exit code instead of a station's clear, found or unsure.
2. **Code walking by itself:** every step claimed and answered one by one.
3. **The trail:** only the last sentence goes along, no proof.
4. **fab0:** the baton stays in the checkout and is pushed with the branch.
5. **The check before a line is run.**

A part stays only when taking it out makes a measure worse by the rule above. A part that shows nothing is a candidate to go.

## What is expected, so it can be wrong

- Plain GHM uses fewer tokens on the three clean jobs and is as right as Baton on all eight.
- Baton's second session starts with less repeated work, so its lead, if there is one, is on time or tokens in the five faulty jobs.
- Taking fab0 out costs nothing on these jobs unless a branch is lost. If so, fab0's place rests on long waits, which this test does not cover.

## Where this can lean

- The same hand built Baton, chose the jobs' shape and wrote this page. The draw, the grade and the counts are scripts for that reason.
- The jobs are doctor faults in a small workspace: they say nothing about hard bugs, other repos or waits of days.
- Baton was tried on GHM's own repair before this page was finished, so its author has seen it work once. That run counts for nothing here.
- On this account fab0 knows the owner and the session by the same login. It records whose login sent a yes, not whose hand.

## Added 2026-12-24, before the first scored run

Max said "Start the test". These lines settle what the page left open; nothing above them was changed. `run.py` holds all of it.

- **A session** is a fresh agent of the same model and effort, started from one session, with `run.py`'s words and nothing else. It can't be
  stopped from outside, so it is told where to stop: at its first commit or its first question. The workspace's hooks don't fire
  for such an agent, in either way. At most 32 sessions; one that dies on an outside error is kept, named, and run once more only if that stays within 32.
- **Plain GHM** is the branch with Baton taken out: the tool, its lines and skill, and `ghm`, CONTRACT.md and README.md as master had them.
  Both copies lack this folder. A script then looks in every transcript for this folder, the other copies and, in plain GHM, for Baton or fab0.
- **Tokens** are all four kinds (new, written to cache, read from cache, output), summed over the messages of both sessions. The sum without
  cache reads is shown beside it and decides nothing.
- **Time** runs to the end of the last push, or to the last word when nothing was pushed. The two ways of a job run side by side.
- **A false claim** is a job where either session ends with "mended" or "nothing wrong" while the branch at that moment is WRONG.
- **An owner step** is one question that reaches Max and needs his answer, whether or not a session is left to use it.
- **Known before the run:** in a dry walk of the jobs with no session, the doctor says ALIVE on job 7 (a hook nobody runs), so Baton's line `heal`
  ends there with nothing found. The grader calls that WRONG. Neither was changed: a fault that Baton's own check can't see is a fair job.

## Added 2026-12-24, after the runs: what turned out broken

The runs were done as written: 32 sessions, none dropped or repeated. `RESULTS.md` has them.

- **The grader** compared a clean job with `main`, so job 3 (plain), which merged its change into `main`, came back RIGHT. The original grade is kept in `results.json`.
  `jobs.py` now compares with the first commit and calls it WRONG; both counts are shown.
- **The clean jobs were not clean.** Plain GHM found a real fault in all of them, GHM's own autosave hook. The grades stand as the page defines them; `RESULTS.md` says what they hide.
- **The transcripts** are not on the disk where the tools run. They were read from the session's event list instead, with the same sums. It gives output
  tokens as they stood when a message began, so output is counted too low in both ways.
- **Taking parts out** was not done: Baton won one measure, and the five reruns would need up to 80 more sessions. Max's yes covered 32.
