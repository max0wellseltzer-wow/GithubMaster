**Overall: Run 1 said ALIVE; Run 2 with real git dates says KILLED, and that verdict stands. Run 3 at the end is exploratory and post-hoc and is not a verdict.**

# Run 1 (shallow-checkout dates): ALIVE - novelty by dictionary compression

The 95% interval of the mean paired difference (a) minus (b) excludes zero, with the past compressing better than its shuffled words by 2.0 share points on average (interval 1.4 to 2.6 points). Kill rule not triggered.

Every number below is computed from `results.jsonl` (one row per note per condition) by `novelty.py`. Design: `PREREG.md`.

## Corpus and dating

- Candidate notes: 242. Dated by rule: filename 78, git 3, undated 161. Undated and excluded: 161.
- Git dates were unusable for almost all notes because the checkout is shallow (see PREREG.md); most notes were dated by the YYYY-MM-DD in their file name.
- Targets requested: 60. Skipped for fewer than 10 past notes: 0. Scored: 60. Target date rules: filename 57, git 3.
- Past notes per target: min 17, median 39.0, max 80. Target raw size: min 1186 bytes, median 4858, max 453012.
- Target date range: 2026-10-30 to 2026-11-05.

## Share by condition (compressed / raw; lower means better predicted)

| condition | median share | 95% bootstrap interval |
|---|---|---|
| (a) past-brain | 0.420 | 0.407 to 0.429 |
| (b) shuffled past | 0.433 | 0.426 to 0.445 |
| (c) other project | 0.454 | 0.446 to 0.461 |
| (d) no dictionary | 0.517 | 0.503 to 0.528 |

The earlier note reported medians 0.427 / 0.443 / 0.487 / 0.521 for a / b / c / d.

## Paired comparisons (difference in share; negative means (a) predicts better)

| comparison | n | mean difference | 95% bootstrap interval | sign-flip p (two-sided) |
|---|---|---|---|---|
| a-b | 60 | -0.0195 | -0.0264 to -0.0137 | 0.00005 |
| a-c | 60 | -0.0365 | -0.0461 to -0.0280 | 0.00005 |
| a-d | 60 | -0.0926 | -0.1050 to -0.0809 | 0.00005 |

Minimum possible p with 20,000 flips is 0.00005.

Notes predicted by the past beyond vocabulary by more than 0.02 share (b minus a > 0.02): **19 of 60**.
Distribution of (b) minus (a): min -0.006, 25th +0.004, median +0.011, 75th +0.028, max +0.134.

Secondary check (not used for the verdict), targets of 500 bytes or more only, (a)-(b): n 60, mean -0.0195, interval -0.0264 to -0.0137, p 0.00005.

Post-hoc sensitivity (see Amendment 1 in PREREG.md; not used for the verdict), targets of 65,536 bytes or less only (dropping 3 giant notes that outgrow the 32 KB window), (a)-(b): n 57, mean -0.0206, interval -0.0277 to -0.0144, p 0.00005.

## 10 least predicted notes (highest share under (a)): candidates for most new information

| note | date | raw bytes | past notes | a past | b shuffled | c other | d none |
|---|---|---|---|---|---|---|---|
| library/2026-11-02_gt526-535-results.md | 2026-11-02 | 4081 | 60 | 0.480 | 0.481 | 0.481 | 0.542 |
| handoffs/archive/2026-11-02_1042_29165e98.md | 2026-11-02 | 2260 | 60 | 0.479 | 0.473 | 0.490 | 0.573 |
| library/2026-11-02_gt516-525-results.md | 2026-11-02 | 4397 | 60 | 0.468 | 0.463 | 0.460 | 0.539 |
| savings/2026-10-31_card-hunt-lessons.md | 2026-10-31 | 1270 | 25 | 0.467 | 0.485 | 0.492 | 0.571 |
| handoffs/archive/2026-11-01_2018_b68ca112.md | 2026-11-01 | 1820 | 39 | 0.465 | 0.471 | 0.491 | 0.575 |
| handoffs/2026-11-04_fd671581.md | 2026-11-04 | 8092 | 77 | 0.464 | 0.478 | 0.458 | 0.524 |
| savings/2026-11-02_online-layouts.md | 2026-11-02 | 1562 | 60 | 0.457 | 0.488 | 0.507 | 0.577 |
| ideas/2026-10-31_final-touch-prompt.md | 2026-10-31 | 3714 | 25 | 0.456 | 0.459 | 0.467 | 0.518 |
| savings/2026-11-01_applied.md | 2026-11-01 | 1186 | 39 | 0.454 | 0.480 | 0.528 | 0.616 |
| savings/2026-10-31_usage-atlas-lessons.md | 2026-10-31 | 3321 | 25 | 0.454 | 0.471 | 0.488 | 0.554 |

## 10 most predicted notes (lowest share under (a)): candidates for most redundant

| note | date | raw bytes | past notes | a past | b shuffled | c other | d none |
|---|---|---|---|---|---|---|---|
| handoffs/archive/2026-10-31_1152_0219dacf.md | 2026-10-31 | 2838 | 25 | 0.298 | 0.432 | 0.489 | 0.569 |
| handoffs/archive/2026-11-01_0052_946c83a1.md | 2026-11-01 | 4345 | 39 | 0.323 | 0.415 | 0.450 | 0.516 |
| ideas/2026-11-02_idea-decisions.md | 2026-11-02 | 154701 | 60 | 0.329 | 0.329 | 0.329 | 0.334 |
| ideas/2026-11-02_slop-mining-decisions.md | 2026-11-02 | 453012 | 60 | 0.330 | 0.329 | 0.329 | 0.331 |
| handoffs/archive/2026-10-31_1652_0219dacf.md | 2026-10-31 | 4329 | 25 | 0.355 | 0.426 | 0.470 | 0.538 |
| ideas/2026-11-01_payback-audit.md | 2026-11-01 | 15052 | 39 | 0.368 | 0.373 | 0.382 | 0.417 |
| handoffs/archive/2026-10-30_1810_436b9a9d.md | 2026-10-30 | 2810 | 17 | 0.370 | 0.425 | 0.468 | 0.540 |
| handoffs/archive/2026-10-30_1530_ac5d97f1.md | 2026-10-30 | 3052 | 17 | 0.377 | 0.422 | 0.455 | 0.523 |
| handoffs/archive/2026-10-31_1151_b8d0643a.md | 2026-10-31 | 3924 | 25 | 0.383 | 0.429 | 0.461 | 0.525 |
| ideas/2026-11-02_low-effort-situations.md | 2026-11-02 | 5336 | 60 | 0.386 | 0.392 | 0.412 | 0.465 |

Reading warning: a low share can mean redundancy OR a template, and a high share can mean novelty OR noise (logs, tables of numbers, short notes whose size is dominated by compressor overhead). These lists are places to look, not verdicts on any note. Each ranking row is read only through its raw size and shares above; nobody has read the notes to check.

## What this does and does not show

- It tests whether ordered past text helps beyond word-frequency vocabulary. It does not show understanding, usefulness, or that a low-share note is bad.
- Every target has a different, growing dictionary, and only the last 32 KB of the past is used, so recent notes dominate the dictionary. Targets are not independent samples of 'the brain'.
- Shuffling also destroys line structure and markdown layout, not only word order, so (a) minus (b) includes formatting and phrase reuse, not just meaning.
- The 60 targets are the newest dated notes, many sharing dates; the sign-flip test treats them as exchangeable.
- Dating relies on file names: only 81 of 242 candidate notes could be dated, so 'the past' is that subset, not the whole brain. Notes without a date in their name or a reliable mtime were left out.
- Files under handoffs/archive/ are included (the exclusion list names only _archive/). Handoffs and decision logs are templated or list-like, which pushes shares both ways.
- Notes much larger than 32 KB (three here) mostly compress against themselves, so their shares barely depend on the dictionary.

---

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

---

# Run 3 (exploratory, post-hoc): kill rule would not fire here (interval excludes zero); this is NOT a verdict

Run 3 was designed after seeing Run 2, so it cannot rescue the measure, only explain it. It is Run 2 with these corpus exclusions added and nothing else changed: `_me/archive/`, subfolders of `handoffs/archive/`, `library/ablation/`, `library/stale-law/`, `library/novelty/`, and notes over 65,536 bytes (Amendment 3 in PREREG.md). The Run 2 verdict (KILLED) stands.


The 95% interval of the mean paired difference (a) minus (b) excludes zero, with the past compressing better than its shuffled words by 1.5 share points on average (interval 0.7 to 2.5 points). Kill rule not triggered.

Every number below is computed from `results_run3.jsonl` by `novelty.py --run3 --out results_run3.jsonl --results RESULTS_run3.md`. Design: `PREREG.md` with Amendment 3.


### Corpus and dating

- Candidate notes: 189. Dated by rule: filename 1, git 187, undated 1. Undated and excluded: 1.
- Dates as in Run 2: git first-commit dates (checkout no longer shallow), mtime fallback, undated excluded.
- Targets requested: 60. Skipped for fewer than 10 past notes: 0. Scored: 60. Target date rules: filename 1, git 59.
- Past notes per target: min 119, median 157.5, max 187. Target raw size: min 235 bytes, median 4858, max 62103.
- Target date range: 2026-11-01 to 2026-11-05.

### Share by condition (compressed / raw; lower means better predicted)

| condition | median share | 95% bootstrap interval |
|---|---|---|
| (a) past-brain | 0.424 | 0.411 to 0.440 |
| (b) shuffled past | 0.440 | 0.432 to 0.454 |
| (c) other project | 0.454 | 0.442 to 0.464 |
| (d) no dictionary | 0.514 | 0.493 to 0.533 |

The earlier note reported medians 0.427 / 0.443 / 0.487 / 0.521 for a / b / c / d.

### Paired comparisons (difference in share; negative means (a) predicts better)

| comparison | n | mean difference | 95% bootstrap interval | sign-flip p (two-sided) |
|---|---|---|---|---|
| a-b | 60 | -0.0152 | -0.0252 to -0.0066 | 0.00135 |
| a-c | 60 | -0.0282 | -0.0385 to -0.0195 | 0.00005 |
| a-d | 60 | -0.0860 | -0.0986 to -0.0747 | 0.00005 |

Minimum possible p with 20,000 flips is 0.00005.

Notes predicted by the past beyond vocabulary by more than 0.02 share (b minus a > 0.02): **20 of 60**.
Distribution of (b) minus (a): min -0.052, 25th -0.003, median +0.007, 75th +0.024, max +0.171.

Secondary check (not used for the verdict), targets of 500 bytes or more only, (a)-(b): n 55, mean -0.0181, interval -0.0282 to -0.0092, p 0.00010.

(The 65,536-byte sensitivity line is redundant in Run 3, since the exclusion is already in the corpus.)

### 10 least predicted notes (highest share under (a)): candidates for most new information

| note | date | raw bytes | past notes | a past | b shuffled | c other | d none |
|---|---|---|---|---|---|---|---|
| ideas/2026-11-01_ladder/opus_trap/results.md | 2026-11-01 | 307 | 138 | 0.557 | 0.521 | 0.580 | 0.632 |
| ideas/2026-11-01_ladder/real/results.md | 2026-11-01 | 298 | 138 | 0.550 | 0.537 | 0.581 | 0.644 |
| ideas/2026-11-01_ladder/permission/results.md | 2026-11-01 | 263 | 138 | 0.548 | 0.517 | 0.567 | 0.635 |
| ideas/2026-11-01_ladder/breed/results.md | 2026-11-01 | 385 | 138 | 0.527 | 0.501 | 0.535 | 0.579 |
| ideas/2026-11-01_primordial-soup/brainstorm_pile.md | 2026-11-02 | 235 | 169 | 0.511 | 0.532 | 0.498 | 0.672 |
| library/hold-checks/RESULTS.md | 2026-11-02 | 2853 | 181 | 0.508 | 0.501 | 0.499 | 0.590 |
| ideas/2026-11-01_primordial-soup/FOR_MAX_corpus_findings.md | 2026-11-01 | 1855 | 150 | 0.504 | 0.496 | 0.519 | 0.597 |
| ideas/2026-11-01_primordial-soup/pilot/JUDGE.md | 2026-11-01 | 1169 | 147 | 0.501 | 0.483 | 0.515 | 0.583 |
| ideas/2026-11-01_primordial-soup/gate2/JUDGE_BRIEF.md | 2026-11-01 | 1329 | 138 | 0.497 | 0.489 | 0.512 | 0.582 |
| ideas/2026-11-01_primordial-soup/PILOT_PREREGISTRATION.md | 2026-11-01 | 1798 | 145 | 0.492 | 0.440 | 0.474 | 0.542 |

### 10 most predicted notes (lowest share under (a)): candidates for most redundant

| note | date | raw bytes | past notes | a past | b shuffled | c other | d none |
|---|---|---|---|---|---|---|---|
| ideas/2026-11-01_primordial-soup/gate2/KEPT_FAILED.md | 2026-11-01 | 34525 | 138 | 0.237 | 0.235 | 0.238 | 0.250 |
| handoffs/archive/2026-11-01_2018_b68ca112.md | 2026-11-02 | 1820 | 157 | 0.306 | 0.477 | 0.491 | 0.575 |
| savings/2026-11-02_online-sessions.md | 2026-11-02 | 11023 | 164 | 0.313 | 0.418 | 0.431 | 0.475 |
| ideas/2026-11-02_low-effort-situations.md | 2026-11-02 | 5336 | 165 | 0.328 | 0.398 | 0.412 | 0.465 |
| handoffs/archive/2026-11-01_1700_5a7400e9.md | 2026-11-01 | 5237 | 155 | 0.339 | 0.439 | 0.456 | 0.514 |
| handoffs/archive/2026-11-02_1004_65db4f3a.md | 2026-11-02 | 3990 | 160 | 0.349 | 0.458 | 0.474 | 0.539 |
| library/memory-vein/reports/repos.md | 2026-11-01 | 5492 | 119 | 0.351 | 0.355 | 0.367 | 0.412 |
| ideas/2026-11-01_ladder/sealed_hypotheses.md | 2026-11-01 | 4296 | 138 | 0.379 | 0.380 | 0.385 | 0.423 |
| ideas/2026-11-02_session-f9cfed9b-asks.md | 2026-11-02 | 2397 | 162 | 0.383 | 0.433 | 0.461 | 0.533 |
| library/memory-vein/reports/plugins.md | 2026-11-01 | 19433 | 119 | 0.383 | 0.385 | 0.393 | 0.416 |

Reading warning: a low share can mean redundancy OR a template, and a high share can mean novelty OR noise (logs, tables of numbers, short notes whose size is dominated by compressor overhead). These lists are places to look, not verdicts on any note. Each ranking row is read only through its raw size and shares above; nobody has read the notes to check.

### What this does and does not show

- It tests whether ordered past text helps beyond word-frequency vocabulary. It does not show understanding, usefulness, or that a low-share note is bad.
- Every target has a different, growing dictionary, and only the last 32 KB of the past is used, so recent notes dominate the dictionary. Targets are not independent samples of 'the brain'.
- Shuffling also destroys line structure and markdown layout, not only word order, so (a) minus (b) includes formatting and phrase reuse, not just meaning.
- The 60 targets are the newest dated notes, many sharing dates; the sign-flip test treats them as exchangeable.
- 188 of 189 candidate notes were dated (after the Run 3 exclusions).
- Files under handoffs/archive/ are included (the exclusion list names only _archive/). Handoffs and decision logs are templated or list-like, which pushes shares both ways.
- Notes over 65,536 bytes were excluded in Run 3, so no target here outgrows the 32 KB window.

### Does the clean corpus move (a) minus (b) away from zero?

Yes: on the cleaned corpus the mean difference is -0.0152 share (interval -0.0252 to -0.0066, p 0.00135, against -0.0018 with an interval spanning zero in Run 2), which suggests the Run 2 null was driven largely by the vendored skill files, scripts and giant notes in its corpus, but because the exclusions were chosen after seeing Run 2 this shows only where the signal went, not that the measure is adoptable.

