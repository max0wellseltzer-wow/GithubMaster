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

