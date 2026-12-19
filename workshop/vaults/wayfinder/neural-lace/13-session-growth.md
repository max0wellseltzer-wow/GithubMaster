type: research
status: open
blocked-by: none

## Question

Where does a long session's usage go, and which layer of the lace can reach it?

Answered by a closed account of one long session, each number recomputed by a second reader with its own code, and
by Max's choice among the levers at the end. Where to look first: the session's own transcript (0 model tokens).

## Measured (2026-12-06: the cloud session that built the lace, three days, 2,750 model calls, 23 compactions)

Counted in tokens sent: 680M of context, 99% of it read from the cache, and 3.1M of output.

| what the context was | share |
|---|---|
| the start load (system text, tools, the skills list), sent again on every call | 34% |
| the model's own earlier output, carried | 28% |
| old tool results, carried | 14% |
| what each compaction puts back | 11% |
| not explained (reminders, attachments, the guess of 4 characters a token) | 13% |

Weighed by price (plain input 1, cache read 0.1, one-hour cache write 2, output 5). How the weekly limit weighs
them is not public; the price is the nearest thing known.

| what is paid | share | the rule |
|---|---|---|
| reading again what is already there (stay-rent) | 69% | a token pays 0.1 for every later call it stays for |
| writing what is new into the cache (door-toll) | 15% | a token pays 2 once, on entering |
| the model's output | 16% | 5 once, then door-toll and stay-rent like any other token |

A tool result of 1,000 tokens that enters half way through a stretch of 120 calls costs about 8,000 units. The same
1,000 tokens written by the model cost about 13,000.

- Calls over 200,000 tokens carry 81% of all context. A stretch between two compactions starts at a median of
  114,000 and ends at 366,000, after a median of 120 calls.
- Every compaction came between 366,000 and 379,000 tokens: 92% of a 400,000 window (the container's environment
  holds `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=92`). The house's `autoCompactWindow: 300000` was not in force; see below.
- An earlier compaction, replayed with one summary call and the cache rewrite charged, costs at best 82% of what
  was paid at a window of 200,000 (49 more compactions), 84% at 250,000, 88% at 300,000 and 89% at 150,000 (143
  more). Counted in tokens the same replay says 63% at 200,000: the plain count doubles the gain. The replay is
  kind to the early compaction (the second reader's word: "optimistic"): it takes the work after a summary to go
  on as it did, and a summary loses detail that has to be read again.
- The one-hour cache is the right one here. The session paused 144 times for 5 to 60 minutes; a five-minute cache
  would have cost about 45M units more for those pauses and saved 5M on writes.
- A prompt hook runs before 1.6% of the calls (43 turn starts in 2,737). All three lace pieces sit on the prompt.
- Hunting a reader: round 18's fixes changed the shell reader's answer on 16.6% of 6,731 real commands (12 of 12
  sampled were judged better), round 19's on 0.7%.

Scripts and the second readers' own code: the session's scratch folder `fasc/` (eleven.py, twelve.py, thirteen.py,
checkA to checkD); they read only the transcript.

## The lace's reach (found 2026-12-06)

No hook of the house ran in that session. It starts in `/home/user`, the folder above its seven repos. That folder
has no `.claude`, and the setup's receipt (`GithubMaster/.git/cloudGHM.json`) lists both preset steps as failed.
Checked live: the layout guard, called by hand, refuses a `git mv` of `loadout/kits/hookkit.py` to a new name;
the same words behind `true ||` ran in the session and were not refused. The alarm for a failed setup
(`doctorGHM --start`) is a hook that the failed step would have installed, so nothing said so for three days.
The failure did not come back by hand (the build-time code on a scratch clone exits 0). That code kept no reason;
master's keeps one now.

So a lace piece is worth nothing in a session the preset did not reach, and the sessions that cost most (long,
several repos, in the cloud) are the ones it did not reach.

## Levers, by the share each can touch (Max chooses)

1. The preset reaches the folder a session starts in, and a failed apply is told by something the apply did not
   install. Every lever below waits on this one. (That a cloud session reads its start folder's settings was
   measured by the house on 2026-11-27 with a headless start; it was not checked again here.)
2. The start load, 34% of the context: connectors and skills switched off, and the preset's cut of the skills list
   (not applied in this session).
3. Tool results before they enter, 14% carried plus their door-toll: the house's shrink kits (a PostToolUse hook
   that returns `updatedToolOutput`), which did not run here.
4. A compaction window of 200,000 to 250,000: at most 16% to 18% by price, for two to three times as many
   compactions.
5. The model's output, 16% by price and 28% of the carried context: no lace piece touches it yet.

Made 2026-12-06 by makeGHM.py.
