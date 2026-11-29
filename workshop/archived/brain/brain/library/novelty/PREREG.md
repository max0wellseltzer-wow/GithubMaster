# Pre-registration: does the brain's past predict new notes beyond its vocabulary?

Written before any scored run. Script: `novelty.py`. Outputs: `results.jsonl`, `RESULTS.md`.
Origin: `brain/library/research-2026-11-02/APPLY.md` ran a zlib dictionary test on the last 60 notes
(medians: none 0.521, other-project 0.487, past 0.427, past with words shuffled 0.443), read it as
"mostly vocabulary", and ran no significance test. This experiment runs that test and turns the measure
into a per-note ranking.

## Question
Does the real, ordered text of the brain's past compress a new note better than the same words shuffled?
If not, the measure sees vocabulary, not content, and must not be used as a health score.

## Corpus
- Markdown (`.md`) files under `brain/`, excluding `_archive/`, `_sleep/`, `library/texts/`,
  `library/lean-study/evidence/`, `pipeline/`, `atlas/`, and the new `library/novelty/` folder itself.
- Text is read as utf-8 with errors="replace".

## Dating (and one design decision made before scoring)
Order is by each note's date, taken by the first rule that applies:
1. `git log --diff-filter=A --follow --format=%aI -- <path>`, earliest line.
2. The YYYY-MM-DD in the file's base name.
3. File mtime.
The rule used is recorded per note.

Decision recorded before scoring, after inspecting dates only (no scores): this checkout is shallow
(`.git/shallow` exists, 50 commits). 239 of 242 candidate notes show the same "first added" commit, the
shallow boundary commit (2026-11-04T18:37), which is a checkout artifact, not a writing date. So rule 1 is
accepted only if the commit found is NOT a commit listed in `.git/shallow`. Otherwise fall to rule 2.
Rule 3 (mtime) is accepted only if no more than 5 notes share the same mtime minute; mtimes shared more
widely are checkout artifacts. A note with no acceptable date is "undated" and is excluded from both the
target list and every past (it cannot be placed without risking future leakage). The number of undated
notes is reported.
Date comparisons: git dates compare as full timestamps (converted to UTC), filename dates as that day at
00:00 UTC, mtimes as UTC timestamps. "Strictly before" uses that key, so same-day filename-dated notes are
not each other's past.

## Targets and past
- Targets: the newest 60 dated notes (ties at the cutoff broken by path, ascending).
- Past of target T: every dated note with key strictly before T's key. Targets with fewer than 10 past
  notes are skipped and the number skipped reported. Past size is reported per target.

## Conditions
Each is a deflate dictionary: `zlib.compressobj(level=9, wbits=-15, zdict=D)`. Raw deflate (wbits=-15) is
used for every condition, including "none", so header and dictionary-id bytes do not differ between
conditions. D is capped at 32768 bytes (zlib uses only the last 32 KB) and is always the LAST 32768 bytes
of the condition's text.
- (a) past-brain: past notes concatenated with "\n", oldest first, newest last.
- (b) shuffled-past: the whole concatenated past text split on whitespace, shuffled with
  `random.Random(1234)` (fresh generator per target), joined by single spaces.
- (c) other-project: markdown outside `brain/`: `plans/PLANactive.md` first (if it exists) then the root
  `*.md` files in sorted name order, concatenated with "\n". The slice starts at fixed offset 0 and has the
  same byte length as dictionary (a) (shorter only if the source is shorter).
- (d) none: no dictionary.
Measure: share = compressed_bytes / raw_bytes of the target note (utf-8 bytes).

## Statistics (standard library only)
- Per condition: median share and a percentile bootstrap 95% interval over notes
  (10,000 resamples of the notes, `random.Random(1)`, median of each resample; 2.5th and 97.5th percentiles).
- Paired comparisons (a)-(b), (a)-(c), (a)-(d): per-note differences d = share_a - share_x. Report mean d,
  its percentile bootstrap 95% interval (10,000 resamples, seed 1), and a two-sided sign-flip test on the
  mean (20,000 random sign flips, `random.Random(1)`, p = (1 + #{|mean_flipped| >= |mean_obs|}) / (20000+1)).
  Negative d means the past predicts better than the comparison.
- Beyond-vocabulary count: number of notes with share_b - share_a > 0.02.
- Secondary, not used for the verdict: the same (a)-(b) result excluding targets under 500 raw bytes
  (tiny notes compress poorly and are noisy).

## Ranking
The 10 least predicted notes (highest share under (a)) and the 10 most predicted (lowest share under (a)),
with shares under all four conditions. Reading rule, stated now: a low share can mean redundancy OR a
template; a high share can mean novelty OR noise (logs, tables of numbers). The list is a place to look,
not a verdict on any note.

## Kill rule
If the 95% bootstrap interval of the mean paired difference (a) minus (b) includes zero, the brain's past
predicts new notes no better than its own vocabulary: the measure must not be adopted as a health score and
RESULTS.md starts with "KILLED". Otherwise RESULTS.md starts with "ALIVE", gives the effect size in share
points, and states what it still does not show (notes are not independent, dictionaries differ per target,
compression is not understanding, and so on).

## Deviations
Any change after this point goes in an "Amendment" section below, with what and why.

## Amendment 1 (after the first scored run; verdict rule unchanged)
What: the 500-byte secondary check turned out vacuous (smallest target is 1186 bytes), and some targets
(including about 154 KB and 453 KB; three in all over 65,536 bytes) are far larger than the 32 KB window, so their shares hardly depend on the
dictionary. I added a post-hoc, labeled sensitivity run excluding targets over 65,536 bytes, and caveats
about handoffs/archive/ being included and about only filename-dated notes forming the corpus. Why: honesty
about what the headline number covers. The kill rule, design, seeds and the verdict still come only from the
pre-registered all-targets (a)-(b) comparison.

## Amendment 2 (Run 2)
The dating rule now accepts git dates because .git/shallow is gone, so the corpus is no longer limited to
filename-dated notes. Everything else is unchanged; Run 2 writes `results_run2.jsonl`.

## Amendment 3 (post-hoc sensitivity, exploratory)
Designed after seeing Run 2, so it is not a verdict and does not replace Run 2. It is Run 2 with these
corpus exclusions added and nothing else changed: anything under `brain/_me/archive/`; anything in
subfolders of `brain/handoffs/archive/` (top-level archived handoff notes are kept); `brain/library/ablation/`;
`brain/library/stale-law/`; `brain/library/novelty/`; and any note over 65,536 bytes. Flag `--run3`; results in
`results_run3.jsonl` and `RESULTS_run3.md`. Reason: Run 2's corpus held vendored text and files written this
session that are not the brain's own notes.
