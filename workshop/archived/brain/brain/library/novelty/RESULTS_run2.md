# Run 2 (real git dates): KILLED - novelty by dictionary compression

The 95% interval of the mean paired difference (a) minus (b) includes zero. The brain's past predicts new notes no better than its own vocabulary, so this measure must not be adopted as a health score (kill rule in PREREG.md).

Every number below is computed from `results_run2.jsonl` by `novelty.py --out results_run2.jsonl --results RESULTS_run2.md`. Design: `PREREG.md` with Amendment 2.


### Corpus and dating

- Candidate notes: 246. Dated by rule: git 241, mtime 4, undated 1. Undated and excluded: 1.
- The checkout is no longer shallow (Amendment 2), so git first-commit dates were accepted; 4 notes fell back to mtime and 1 was undated.
- Targets requested: 60. Skipped for fewer than 10 past notes: 0. Scored: 60. Target date rules: git 56, mtime 4.
- Past notes per target: min 185, median 206.0, max 244. Target raw size: min 235 bytes, median 8814, max 453012.
- Target date range: 2026-11-02 to 2026-11-05.

### Share by condition (compressed / raw; lower means better predicted)

| condition | median share | 95% bootstrap interval |
|---|---|---|
| (a) past-brain | 0.410 | 0.395 to 0.422 |
| (b) shuffled past | 0.414 | 0.402 to 0.430 |
| (c) other project | 0.417 | 0.402 to 0.430 |
| (d) no dictionary | 0.453 | 0.428 to 0.469 |

The earlier note reported medians 0.427 / 0.443 / 0.487 / 0.521 for a / b / c / d. Run 1 here gave 0.420 / 0.433 / 0.454 / 0.517.

### Paired comparisons (difference in share; negative means (a) predicts better)

| comparison | n | mean difference | 95% bootstrap interval | sign-flip p (two-sided) |
|---|---|---|---|---|
| a-b | 60 | -0.0018 | -0.0076 to +0.0039 | 0.55307 |
| a-c | 60 | -0.0033 | -0.0089 to +0.0025 | 0.26454 |
| a-d | 60 | -0.0464 | -0.0545 to -0.0390 | 0.00005 |

Minimum possible p with 20,000 flips is 0.00005.

Notes predicted by the past beyond vocabulary by more than 0.02 share (b minus a > 0.02): **5 of 60**.
Distribution of (b) minus (a): min -0.083, 25th -0.002, median +0.004, 75th +0.008, max +0.099.

Secondary check (not used for the verdict), targets of 500 bytes or more only, (a)-(b): n 59, mean -0.0021, interval -0.0078 to +0.0038, p 0.48888.

Post-hoc sensitivity (see Amendment 1 in PREREG.md; not used for the verdict), targets of 65,536 bytes or less only (dropping 2 giant notes that outgrow the 32 KB window), (a)-(b): n 58, mean -0.0019, interval -0.0077 to +0.0040, p 0.54892.

### 10 least predicted notes (highest share under (a)): candidates for most new information

| note | date | raw bytes | past notes | a past | b shuffled | c other | d none |
|---|---|---|---|---|---|---|---|
| ideas/2026-11-01_primordial-soup/feed_packs/2026-11-02_cloud/D203_draft.md | 2026-11-02 | 980 | 187 | 0.572 | 0.490 | 0.481 | 0.592 |
| ideas/2026-11-01_primordial-soup/brainstorm_pile.md | 2026-11-02 | 235 | 185 | 0.528 | 0.511 | 0.498 | 0.672 |
| ideas/2026-11-01_primordial-soup/feed_packs/2026-11-02_cloud/README.md | 2026-11-02 | 3249 | 187 | 0.511 | 0.455 | 0.454 | 0.525 |
| handoffs/archive/2026-11-02_run3-idea-backlog-and-slop-mining/scripts/BRIEF.md | 2026-11-02 | 1166 | 191 | 0.510 | 0.516 | 0.533 | 0.613 |
| _me/archive/startup_2026-11-03/global-skills/.trash/1793346900644-10616-e95baece552d05da1cff342a79392c41-z30kX2/internal-comms/examples/general-comms.md | 2026-11-03 | 602 | 206 | 0.510 | 0.528 | 0.530 | 0.603 |
| library/hold-checks/RESULTS.md | 2026-11-02 | 2853 | 204 | 0.497 | 0.498 | 0.499 | 0.590 |
| handoffs/archive/2026-11-02_run3-idea-backlog-and-slop-mining/scripts/EXTRACT.md | 2026-11-02 | 1068 | 191 | 0.486 | 0.460 | 0.487 | 0.572 |
| library/2026-11-02_gt516-525-results.md | 2026-11-02 | 4397 | 190 | 0.484 | 0.456 | 0.460 | 0.539 |
| handoffs/2026-11-04_fd671581.md | 2026-11-04 | 8092 | 237 | 0.483 | 0.468 | 0.458 | 0.524 |
| library/2026-11-02_gt526-535-results.md | 2026-11-02 | 4081 | 196 | 0.482 | 0.471 | 0.481 | 0.542 |

### 10 most predicted notes (lowest share under (a)): candidates for most redundant

| note | date | raw bytes | past notes | a past | b shuffled | c other | d none |
|---|---|---|---|---|---|---|---|
| library/ablation/run2/DRAFT_NOTES.md | 2026-11-05 | 12071 | 241 | 0.253 | 0.263 | 0.259 | 0.291 |
| library/stale-law/REPORT.md | 2026-11-05 | 26869 | 244 | 0.259 | 0.258 | 0.255 | 0.280 |
| _me/archive/startup_2026-11-03/global-skills/.trash/1793346899921-10616-38adffee966c9e884728aded5513dd57-KoBJtf/pdf/FORMS.md | 2026-11-03 | 11854 | 206 | 0.319 | 0.323 | 0.324 | 0.340 |
| _me/archive/startup_2026-11-03/global-skills/.trash/1793346899921-10616-38adffee966c9e884728aded5513dd57-KoBJtf/pdf/REFERENCE.md | 2026-11-03 | 16692 | 206 | 0.320 | 0.317 | 0.322 | 0.332 |
| ideas/2026-11-02_slop-mining-decisions.md | 2026-11-02 | 453012 | 195 | 0.329 | 0.329 | 0.329 | 0.331 |
| _me/archive/startup_2026-11-03/global-skills/.trash/1793346900523-10616-9e50a00f48cc180b26e581678d7d29dc-N3eTkx/computer-use/SKILL.md | 2026-11-03 | 12857 | 206 | 0.335 | 0.341 | 0.341 | 0.365 |
| _me/archive/startup_2026-11-03/global-skills/.trash/1793346900130-10616-c4d03f17c815ac5f71c794448afb2982-2mpnz5/skill-creator/agents/analyzer.md | 2026-11-03 | 10528 | 206 | 0.337 | 0.339 | 0.345 | 0.366 |
| _me/archive/startup_2026-11-03/global-skills/.trash/1793346900130-10616-c4d03f17c815ac5f71c794448afb2982-2mpnz5/skill-creator/agents/comparator.md | 2026-11-03 | 7287 | 206 | 0.337 | 0.341 | 0.344 | 0.371 |
| _me/archive/startup_2026-11-03/global-skills/.trash/1793346900130-10616-c4d03f17c815ac5f71c794448afb2982-2mpnz5/skill-creator/references/schemas.md | 2026-11-03 | 17977 | 206 | 0.338 | 0.342 | 0.344 | 0.365 |
| _me/archive/startup_2026-11-03/global-skills/.trash/1793346900532-10616-9b3745fd48aa4cbc3788f7a0fce256f4-G7fIQh/built-in-browser/SKILL.md | 2026-11-03 | 6529 | 206 | 0.341 | 0.345 | 0.345 | 0.377 |

Reading warning: a low share can mean redundancy OR a template, and a high share can mean novelty OR noise (logs, tables of numbers, short notes whose size is dominated by compressor overhead). These lists are places to look, not verdicts on any note. Each ranking row is read only through its raw size and shares above; nobody has read the notes to check.

### What this does and does not show

- It tests whether ordered past text helps beyond word-frequency vocabulary. It does not show understanding, usefulness, or that a low-share note is bad.
- Every target has a different, growing dictionary, and only the last 32 KB of the past is used, so recent notes dominate the dictionary. Targets are not independent samples of 'the brain'.
- Shuffling also destroys line structure and markdown layout, not only word order, so (a) minus (b) includes formatting and phrase reuse, not just meaning.
- The 60 targets are the newest dated notes, many sharing dates; the sign-flip test treats them as exchangeable.
- 245 of 246 candidate notes were dated, so the past is nearly the whole brain this time.
- Files under handoffs/archive/ are included (the exclusion list names only _archive/). Handoffs and decision logs are templated or list-like, which pushes shares both ways.
- Notes much larger than 32 KB (two over 64 KB here) mostly compress against themselves, so their shares barely depend on the dictionary.

### Do Run 1 and Run 2 agree?

No: Run 1 (ALIVE, mean difference -0.0195 share, interval -0.0264 to -0.0137) did not replicate in Run 2 (KILLED, mean difference -0.0018, interval -0.0076 to +0.0039), so the Run 1 effect should not be trusted; Run 2 uses 245 dated notes and targets 185 or more past notes each, but also pulls in vendored third-party skill files under `_me/archive/` and scripts under `handoffs/archive/`, and Run 2 targets are all from 2026-11-02 to 2026-11-05.
