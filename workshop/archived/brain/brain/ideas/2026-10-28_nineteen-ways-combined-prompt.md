# Nineteen ways through one prompt made of Max's own words (PC session max-d8, 2026-10-27/28)

Max asked for a prompt made from his earlier prompts, word for word, run in the 19 most productive ways,
each giving one codeable thing. The prompt, crossed with phrase_sex.py from his typed prompts:

> make absolutly sure none of our directory is wasting tokens; did we get measurments to finally fix the
> problems and acheve our goals; commit and sync just switched topics and all my previous required task where completed

Status words: LANDED (committed and pushed), INSTALLED (live on this PC, not in git), FOUND (evidence, code not
written yet), PROPOSED (an idea with a concrete next step).

| # | Way (skill) | What it found | Codeable item | Status |
|---|---|---|---|---|
| 1 | literal-execution: "wasting tokens" | topic_switch.py read the whole 40 MB transcript on every prompt: 10-20 s cold, 1.7 s warm | read only the last 4 MB | INSTALLED (0.3-0.9 s, same output on a switch and on a follow-up) |
| 2 | literal-execution: same hook | it counted only prompts whose content is a string, so prompts sent as a list were missed | typed_text() takes text blocks from a list with no tool result | INSTALLED |
| 3 | "did we get measurements" | rot_probe printed peak 0 MB: GetProcessMemoryInfo failed because GetCurrentProcess's handle was cut to a c_int | set restype HANDLE and argtypes, as tv-lens/lens/courtesy.py:72 already does | FOUND (only scratch code had the bug; tracked code is right) |
| 4 | word-sex "mearning" (measure + warning) | a failed reading printed as 0 MB, a real-looking number | a memory probe that prints FAILED when the call returns 0, never a number | PROPOSED |
| 5 | "finally fix the problems" | every fred run ended FAILED 1: WILL5000PR is a 404 (FRED removed the Wilshire indexes; SP500 gives 200) | drop it from FRED_SERIES and FRED_ONLY | LANDED tv-harvest e3b919b |
| 6 | sequel-view on that landing | "anything that still references the series breaks silently" | searched every tv-* project: only archives.py named it | checked, none |
| 7 | finish-everything: harvest-fred.cmd | the job ran fred twice; the second run did nothing (SKIPPED 312, 2.2 s) | deleted the second line of data/jobs/harvest-fred.cmd (backup in the scratchpad) | INSTALLED (the file is not in git) |
| 8 | crosspollination (cross-breed / symbiosis) | tv-lens has a correct memory probe; scratch code had a broken copy | move courtesy.py's probe into tv-core as one shared peak_mb() | PROPOSED |
| 9 | FAILURES.jsonl as a measurement | the same dest failed run after run and nothing said so | a check that names any dest failing on 3 runs in a row | PROPOSED |
| 10 | hook-cost-ledger | compact_warn.py (1.3 s warm) and handoff_watch.py's last_context() also read the whole transcript | the same tail read; last_context gives the same answer from the tail | PROPOSED |
| 11 | cosmologist | forward.score prints "excess" (liquid_movers -4.05, distressed_flags -10.237) with no error bar | add a standard error from the per-stock spread next to excess | PROPOSED |
| 12 | add-a-dimension | all 8 scored rows have as_of 2026-10-09: one date, no time axis | score every as_of and show the trend per screen | PROPOSED |
| 13 | watershed | topic_switch uses one fixed 20% overlap cut | split the prompt-overlap series at its valleys to find topic edges | PROPOSED |
| 14 | triage | 19 items, capacity for 3 landings tonight | landed 5, installed 1, 2, 7; the rest wait | done |
| 15 | fascination-forge | "does a failed reading look like a real number?" | sketch: plant a failed call, the probe must say FAILED (armed tripwire) | PROPOSED |
| 16 | "commit and sync" | the live C:\Autotrade root and tv-harvest are behind origin after this landing | pull the live tree (land-a-change live_sync.py) | PROPOSED |
| 17 | skill-maestro | run 25ee1b06ef and 7 older runs are unrated | rate each pick with fit and rate | PROPOSED (not rated yet) |
| 18 | living-prompt | the combined prompt is itself reusable | keep it here as a seed for the next combined prompt | done (this file) |
| 19 | hl9-rules / "all my previous required task where completed" | item 15 in MAX_ONLY (short words in the rule hook) still waits for Max | nothing to code until he answers; default `15 leave` | waiting for Max |

Hooks live in ~/.claude/hooks and are not in git. The backup of the old topic_switch.py is in this
session's scratchpad.
