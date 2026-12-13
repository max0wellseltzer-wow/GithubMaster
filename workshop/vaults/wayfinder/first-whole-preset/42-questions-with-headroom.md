# 42: questions with headroom

Goal anchor (Max's, verbatim): "Cut a long multi-session project's billed tokens by more than 50% against bare, with
answers still right, proven 5 v 5."

Why this ticket: ticket 27's sheet (13 kinds) got 48 of 48 from bare haiku, so it cannot show a preset making answers
worse. This ticket adds kinds a careless or context-starved session should get wrong and a careful one right, with
keys still computed by code and checked in two fresh copies, then asks bare haiku.

## Results

| Item | State | Number |
|---|---|---|
| 10 new kinds in `workshop/bench/sheetsGHM.py` (`--kinds hard`, or a comma list) | done | selftest 18 of 18 ok; 3 first mutations and 8 from the second reader each fail it (below) |
| Sheet 1, `sheets-headroom.toml` (7 kinds, seed 42) | done, run once | bare haiku 41 of 42 right, $0.2198 list |
| Sheet 2, `sheets-lists.toml` (3 long-list kinds, seed 42) | done, run once | bare haiku 40 of 40 right, $0.2257 list |
| Target: haiku misses 15-40% of fair questions | **killed** | 0 fair misses in 82 questions (0%) |
| Old 13-kind sheet still the same bytes | done | regenerated at 65fb0461, seed 27: only line 1 differs (the repo folder's name) |

Paid spend: $0.4455 list of the $3 cap, 82 rows in `workshop/bench/usage.txt` (labels `sheets-headroom.toml
dcd496ca6740` and `sheets-lists.toml e33e9ba6ab6f`). Both sheets are pinned in `base.txt` to 4aa7bbe4, the commit
they were made from. No build questions, so the keeper has nothing to check.

Per kind, bare haiku, one run each:

| Kind | Trap (WHY_HARD) | Asked | Missed | Miss fair? |
|---|---|---|---|---|
| hook_count | grep for `"Stop"` counts docstrings, misses single quotes (under loadout/: ast 24, grep 26) | 6 | 0 | - |
| piece_presets | two hops: defining file, up to its piece folder, count presets | 6 | 0 | - |
| preset_set | exact sorted list of 2-5 preset names | 6 | 1 | no: format. `preset_set-24` said "... z-fuse and z-fuse-5m", the right five names, with "and" for the last comma |
| family_presets | grep for the family also hits preset prose | 6 | 0 | - |
| deep_line | line past 2,000 in a 3,346-5,874 line file | 6 | 0 | - |
| near_def | `def name(` also text in a string elsewhere | 6 | 0 | - |
| none_def | `def name(` only in strings; answer `none` | 6 | 0 | - |
| hook_set | 4-16 piece names from every installer's dict keys | 17 | 0 | - |
| piece_set | two hops, then every preset that lists the piece | 16 | 0 | - |
| family_set | 4-12 preset names by a prefix inside `pieces` | 7 | 0 | - |

The three list kinds say the format with an example (`like a, b, c`), after the preset_set miss.

## What is a result and what is a lead

Result:
- The generator's checks: all 56 candidates of sheet 1 and all 41 of sheet 2 gave one answer in two fresh copies and
  matched the truth computed in Python (generator logs: made = kept for every kind; no key 0, nondeterministic 0, wrong 0).
- The kill, as far as one run a sheet can make one: these 10 kinds give bare haiku no headroom. 81 of 82 right, and
  the one miss is format, not finding. Haiku ran a python command in 50 of the 82 transcripts (Bash in 73; tool
  calls over all 82 rows: Bash 246, Grep 60, Glob 17, Read 12): it mostly computes the answer the way the key does, so
  the traps (grep near misses, the 2,000-line read cap, "none") rarely get a chance to fire.

Lead (not a result):
- One run a sheet. Ticket 27 saw haiku move 1-3 questions between runs on the same sheet; a second run could miss a few.
  It would not reach 15%.
- These kinds may still part a context-starved arm (a preset that cuts tools or output) from bare. Not run.

## Weakest point

The traps were picked by how grep and Read fail, but bare haiku did not use grep and Read as its answer: it scripted.
A question whose answer a 10-line script computes is a question haiku with Bash gets right. Any kind whose key is a
short script inherits this, so the whole approach "key computed by code" pushes toward questions a model can compute
the same way.

## Next decider

Max decides between two ways on. (a) Keep these sheets and run them on a starved arm (one with Bash cut or output
capped): the question was never "can haiku do it" but "does a preset make it worse", and bare at the ceiling is fine
for that if the starved arm falls. About $0.23 a run. (b) Give up lookup sheets for headroom and use work tasks, where
ticket 23's wide-resume already sits at haiku 6 of 10.

## Files

- `workshop/bench/sheetsGHM.py`: HARD_KINDS, WHY_HARD, hard_pool, one_order, `--kinds`; selftest grown by the made-up
  repo's installers, presets, a string fixture and a 2,000-plus line file, each answer known by construction; after
  the second reader, also a SubagentStop near miss, presets `a-z` and `ab`, a `base` family in every preset, a file
  that does not parse, a dot folder and a short file with a long function, and six checks over the whole pool
- `workshop/vaults/wayfinder/first-whole-preset/sheets-headroom.toml` (label `dcd496ca6740`)
- `workshop/vaults/wayfinder/first-whole-preset/sheets-lists.toml` (label `e33e9ba6ab6f`)
- `workshop/vaults/wayfinder/first-whole-preset/base.txt`: two pin lines
- `workshop/bench/usage.txt`, `workshop/bench/exams.txt`: the bench's own rows

Mutations of the selftest, each in a scratch copy outside the repo, each failing it:
1. deep_line takes the nearest def above the line, ended or not (key and truth): "every hard answer..." fails on deep_line
2. hook kinds count any string constant holding the event, docstrings included (key and truth): fails on hook_count and hook_set
3. the piece folder is taken one folder too high (key and truth): "all 10 hard kinds asked" fails

## Second reader

A skeptic broke the code 8 ways in a scratch copy; 7 survived the 12-check selftest. I ran its script
(`scratchpad/mutate.py`) on the commit before this fix: M1, M2, M4, M5, M6, M7, M8 SURVIVED, M3 CAUGHT, as reported.
Every finding was real. The fix is in the selftest only (`make_repo` and `selftest`); `hard_pool` and the sheets did
not change. The selftest now also checks every hard candidate in the whole pool, not only the 30 it samples. Against
the fixed code all 8 mutations are CAUGHT, and the selftest is 18 of 18 ok.

| Finding | Done |
|---|---|
| `Stop` matched as a substring also counts `SubagentStop` (M1) | installer `guard.six` holds `SubagentStop` and `PreCompact` keys, no `Stop`; check: the Stop counts stay 4 and `guard.six` is in no answer |
| no check that deep_line lines are past 2,000 (M4) | `pkg/short.py`, 32 lines, one 32-line function; check: every deep_line line is past 2,000 and none is in the short file |
| the guard against a `def` in an unparsed or dot-folder file is untested (M7) | `pkg/broken.py` (does not parse) holds `def ghost_two(`, `.tools/side.py` holds `def ghost_three(`; check: no question asks either name |
| sort-order and range guards untested (M2, M5, M6, M8) | presets `a-z` and `ab` hold `guard.five` (`a-z` sorts first as written, `ab` first with the hyphen dropped); `base.core` is in all 11 presets; `preset-eight` alone holds `guard.seven`; checks: every list has 2 or more names in one order under all three sort keys, no family count equals the number of presets, no single-holder piece_set |

## Not verified

- Sheet 1 was made before the list kinds existed; that the current generator writes its bytes again with
  `--kinds hook_count,piece_presets,preset_set,family_presets,deep_line,near_def,none_def` was not re-run (20 minutes).
  Its first line names the repo folder `base` (the scratch folder it was made from), not GithubMaster.
- No sonnet or opus run, no preset arm, no second haiku run.
- Which of the 50 python commands were the deciding step: counted by a text match on the transcripts' commands,
  not read one by one.
