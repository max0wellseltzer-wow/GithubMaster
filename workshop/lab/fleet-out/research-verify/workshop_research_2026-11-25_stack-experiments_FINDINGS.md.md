I checked FINDINGS.md against the two sources it names: `RESULTS.md` and `results.jsonl` (FINDINGS.md:5). I also read the two preset JSON files it points to. Most numbers match `RESULTS.md`, but its lean-long baseline (the starting setup every row is compared to) doesn't, and several rows have a different run count from the note. `RESULTS.md` looks like it was regenerated after more runs, possibly the 2026-11-28 re-measure the presets mention (`lean-skeleton.json:3`). That is my reading, not something a line states.

**How I checked:** `RESULTS.md` compares every arm to `current` (the repo as committed), not to lean-long (`RESULTS.md:4`). It prints costs rounded to 4 decimal places. So the "vs lean-long" percentages below are my own sums of rounded values. "Consistent" means the claim falls inside that rounding.

## The baseline and the run counts don't match

| Claim | Source | Verdict | Source line |
|---|---|---|---|
| Haiku lean-long $0.00293, 15 runs (FINDINGS.md:22,24) | RESULTS.md | **NOT SUPPORTED** | `\| leanlong \| leanlong \| 30 \| 30/30 \| 0.0032 \| -12% …` (RESULTS.md:60) |
| Sonnet lean-long $0.225, 2 runs (FINDINGS.md:22,24) | RESULTS.md | **NOT SUPPORTED** | `\| leanlong \| leanlong \| 6 \| 6/6 \| 0.3118 …` (RESULTS.md:75) |
| 848 headless sessions (FINDINGS.md:3) | RESULTS.md / results.jsonl | **NOT SUPPORTED** by RESULTS.md. Its run counts add up to 879 haiku + 26 sonnet = 905. `results.jsonl` itself: **NOT CHECKED** (I read only 3 lines; it can't be counted that way) | Run columns, RESULTS.md:10-64, 70-76 |
| 55 arms (FINDINGS.md:3) | RESULTS.md | **SUPPORTED** (55 haiku rows) | RESULTS.md:10-64 |
| Split into 20 single cuts / 18 CLI crosses / 17 settings forms (FINDINGS.md:3) | — | **NOT CHECKED** (RESULTS.md doesn't label arms by kind) | — |
| Haiku: 5 questions × 3 runs; Sonnet: 2 runs per arm (FINDINGS.md:4-5) | RESULTS.md | Haiku: consistent (15 runs per arm). Sonnet: **NOT SUPPORTED** for some arms (skeletonp, bonep and leanlong show 6 runs) | RESULTS.md:72,74,75 |

## Decision table (FINDINGS.md:24-30), using the note's own $0.00293 / $0.225 baselines

| Row | Claim | Matching arm | Verdict |
|---|---|---|---|
| + Skeleton style | -22% / -33% | `ll+style` 0.0023 / 0.1514 (RESULTS.md:35,73) | **SUPPORTED** (-21% / -33%) |
| + core tools + Skeleton | -44% / -39% | `ll+core+style` 0.0016 / 0.1365 (RESULTS.md:25,71) | **SUPPORTED** (about -45% / -39%) |
| + core, no subagents, Skeleton | -55% / -44% | `ll+agent+style` 0.0013 / 0.1250 (RESULTS.md:16,70) | **SUPPORTED** (about -56% / -44%) |
| lean-skeleton whole | -52% / -26% | `skeletonp` 0.0016 (30 runs) / 0.1728 (6 runs) (RESULTS.md:22,74) | **NOT SUPPORTED** (works out to about -45% / -23%, and the run counts differ). `lean-skeleton.json:3` repeats "haiku -52%, sonnet edit -26%", but that file just restates this note, so it isn't independent evidence |
| lean-bone whole | -51% / -41% | `bonep` 0.0015 (30 runs) / 0.1376 (6 runs) (RESULTS.md:18,72) | **NOT SUPPORTED** (about -49% / -39%, run counts differ). `lean-bone.json:3` repeats the same figures |
| CLI skeleton (terse) | -54% / +68% | `skel+cave` 0.0013 / 0.3780 (RESULTS.md:17,76) | **SUPPORTED** (about -56% within rounding / +68%) |
| Skeleton alone vs today's lean-long: -32% haiku (FINDINGS.md:20) | — | — | Plausible: `lean-skeleton.json:3` says "-32% against the core tools alone (15/15 right both)". The matching RESULTS.md row isn't clear, so **NOT CHECKED** |

## Lessons (FINDINGS.md:34-46)

| Claim | Verdict | Source line |
|---|---|---|
| Core denies take the prefix (tokens in the first request) to 11,937 | **SUPPORTED** | `ll+core … avg prefix 11937` (RESULTS.md:36) |
| 8,970 without Task | **SUPPORTED** | `ll+agent+style … 8970` (RESULTS.md:16) |
| Starting prefix 19,806 | **NOT SUPPORTED** | leanlong prefix is `28026` (RESULTS.md:60); no row shows 19806 |
| Style cuts turns 3.6 → 2.5 | Half supported: ll+style is `2.5` (RESULTS.md:35), but leanlong is `3.8`, not 3.6 (RESULTS.md:60) | |
| Replacing the system prompt cost +68% on the edit, with many more turns | **SUPPORTED** | `skel+cave … 0.3780 … 35.0` turns, against about 10-11 for the others (RESULTS.md:76) |
| The edit session ran 900+ s | **NOT CHECKED** (RESULTS.md has no time column; jsonl has `secs` but I didn't scan it) | |
| Neutral cuts: low effort -1%, skill listing -4%, hooks off -5%, graphify MCP off +3%, app denies +3%, symbol index file +6% | **SUPPORTED** within rounding (my sums give -1%, -4%, -4%, +2%, +2%, +6%) | `ll+lowset 0.0029`, `ll+noskill2 0.0028`, `ll+nohooks 0.0028`, `ll+nograph 0.0030`, `ll+appdeny 0.0030`, `ll+map 0.0031` (RESULTS.md:46,42,41,49,50,56) |
| App denies save 2,255 prefix tokens | Holds only against the unsupported 19,806 (19,806 − 17,551) | `ll+appdeny … 17551` (RESULTS.md:50) |
| Pasted index +3%, 27k tokens | **SUPPORTED** (compared to current) | `mapinject … 0.0037 \| +3% … 49633` against current's `22275` (RESULTS.md:63,62) |
| Core denies alone -18% | **SUPPORTED** | `ll+core … 0.0024` (RESULTS.md:36) |
| Single cuts: 4 tools -46%, Bash only -48%, safe-mode -29%, stop -22%, one-chain -19%, effort low -18% | **SUPPORTED** | RESULTS.md:31, 29, 40, 43, 47, 48 |

## What was built, and the traps

- **lean-skeleton = lean-long + tools.core + skills.skeleton, subagents kept:** **SUPPORTED**. Its pieces include `"tools.core"`, `"subagents.base"` and `"skills.skeleton"` (`lean-skeleton.json:7,19,20`).
- **lean-bone uses `tools.core --no-agents` and drops subagents.base:** **SUPPORTED**. Its pieces include `"tools.core --no-agents"` and have no subagents.base (`lean-bone.json:7-19`). It also says "subagents (Agent/Task denied)" (`lean-bone.json:69`).
- **The Skeleton style has `keep-coding-instructions: false` plus five rules, and `--no-agents` denies Agent/Task:** **NOT CHECKED**. I couldn't find the kit files (`kit.json` and `README.md` don't exist in either kit folder).
- **tools.core came from another session and was merged first:** **NOT CHECKED**.
- **Traps** (Stop hook with `--strict-mcp-config`, `--bare` login failure, `presetGHM.py` refusing non-git folders, FINDINGS.md:50-53): **NOT CHECKED**. The note names no source for these. RESULTS.md does show `baref` arms with 0/15 right at $0, which fits `--bare` failing every run (RESULTS.md:10-11).
