# USAGE DISCOVERY HARNESS (math-discovery, repurposed for Claude usage; v0.1, 2026-11-24)

*Standing orders for finding what really saves Claude usage over weeks, and for killing the far larger number of
savings that only look real. Built from `math-discovery.md` (two gates, yield principle, kill-log, single point of
failure) and run inside the oscillatory stack (`skill-library/oscillatory-stack`): every experiment is one beta
attack of a locked cycle. It carries no results: results live in GithubMaster's ticket 21 pages and the bench's
`usage.txt`.*

## 0. What it can and cannot do
It cannot make a skill save usage. It steers tests to where savings hide and makes every claim pass two gates.
A good session kills many claimed savings per real one. "It costs more" and "it is a tie" are results, filed at
full prominence. A saving measured inside one session says nothing about a saving across sessions, and the reverse.

## 1. The failure it exists to stop
Not error: SELF-MEASURED SAVINGS. A skill's own page, its author, or the session that just built it will report the
saving it hoped for. Every rule below is built against that. The session that makes a claim never scores it.

## 2. Grades (one per claim)
S0 billed: read from `modelUsage` rows of the bench, totals that add up. S1 replayed: the same task re-run by a
different session, saving reproduced. S2 pattern: one run or one task; names the decider. S3 the author's own
number (a page's "about 38% fewer"). A derived claim takes its weakest input's grade.

## 3. The two gates (in order, never skipped)
GATE 1, REAL. Against the noise floor (E0: bare against bare, the same task, 5 runs a side): a saving is REAL only if
it beats what noise alone crowns. Every experiment arms a TRIPWIRE first: a planted effect of known size the measure
must detect (a hard output cap, a fact only memory can carry, a wrong number, a nonce planted by ANOTHER session the
tested session never saw). Tripwire not detected = the experiment is VOID, whatever it shows.
GATE 2, NEW. Search the standard name of the object before calling a lever new: "prompt caching", "cache TTL",
"context compaction", "prompt compression (LLMLingua)", "retrieval-augmented memory (MemGPT)", "LLM routing
(FrugalGPT)", "tool definition overhead", "ski rental problem". Report KNOWN (Claude Code or the literature already
does it: cite) / KNOWN-REMEASURED (our numbers on our setup; most of what we find, and worth having) /
NEW-TO-SEARCH (queries shown).

## 4. The gauntlet after the gates
NET: after the lever's own load cost (its skill text, hook output, tool schemas, paid every request).
WHERE: which token kind moved (cache read, cache write 5m/1h, fresh input, output) and which session paid it.
HORIZON: one session / two sessions / N sessions; state the break-even N.
WEIGHT: the ranking under three weightings (list price; cache-discounted; output-heavy, the plan meter's guess);
a ranking that flips is a finding about the weighting, not the lever.
RUIN: right answers kept; a terse register that drops a planted caveat is ruined.
Bins: SAVES / COSTS / TIE / VOID / UNDERPOWERED.

## 5. Steering (where savings are dense; never a grade)
Yield: an under-studied object (a session boundary, a compaction, a cache rebuild, a helper's return) x a tool from
far away (rate-distortion, ski rental, renewal theory, LRU eviction, Amdahl) x a cheap decider (one bench row).
Push to the break: the clip size where re-fetching starts, the handbrief length where recovery stops rising, the
idle gap where a rebuild beats keeping warm, the compaction count where recall collapses. Study the break.
Follow the surprise; synergy before solo (a language that loses alone may win paired); amortize before you kill
(a loader cost paid once per session can be repaid by session 3).

## 6. The loop (one cycle = one oscillation)
1. ALPHA: the object, its intensity (a MEASURED number when one exists), the lock sentence and near list, the
   rejection set (hotter rivals, each breaking one of the cycle's `obeys`). Commit and push the lock BEFORE any run.
2. BETA: pre-register the expected result, arm the tripwire, run (bench rows), gate 1, gate 2, gauntlet.
3. GAMMA: Rule-omega audit of the cycle itself; softenings found; the next object is one of them.
4. Append the cycle (prev_sha) and run `oscillatory_audit.py LOG --git REPO`; a finding is the next object.
5. Kill-log line: object, outcome bin, grade, horizon, the decider that settled it.

## 7. Single point of failure: the meter
Every result assumes the bench's token numbers are what Max pays in usage. Stress it once a week: one fixed task 5
times (variance); bench rows against the session's own cost-state; the three weightings above. Until the plan's usage
meter itself is read against a bench run, every dollar here is list price, and says so.

*One line: plant the truth before measuring, let another session score it, beat noise before claiming, search the
name before saying new, count the loader and the horizon, and file every killed saving as proudly as a kept one.*
