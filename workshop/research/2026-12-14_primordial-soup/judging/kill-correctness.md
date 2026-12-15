# KILL stage, skeptic lens CORRECTNESS (2026-12-14)

I re-ran each claim's measurement on the `primordial` worktree (1,432 non-merge commits, 24,777 events now; the
soup JSONs saw 24,539 to 24,544 events). My scratch scripts are in /tmp/kc (a.py, b.py, c.py, d.py). They are not
committed.

| Claim | Verdict | One line |
|---|---|---|
| C1 streak>=2, ~8x, 8 of 8 runs | WEAKENED | The lift is mostly a "this file will be edited again" effect, not a fix effect. The 8 runs used one dataset. The positives are a few clustered fix commits. |
| C2 16x on newest 300 | WEAKENED (as support for C1, REFUTED) | Its base rate comes from a different population (the whole 300-commit universe). A like-for-like base gives 8.7x. It measures "in the next commit", not fixes. |
| C3 mizueth 136 / 24 | REFUTED as a hook (the numbers reproduce) | The hatched hook cannot compute `streak` or `added`, so it fires on every edit. The 24 come from 7 fix commits. |
| C4 relative churn AUC 0.30, column removed | REFUTED | There was never a column to remove. AUC 0.30 is a strong inverted signal, not a useless one. "Size" is read at the end of the test window. |
| C5 claims.files path:N past end | HOLDS (mechanics) / "useful" unproven | It catches backticked pointers. It misses range ends. It false-fires on historical pointers. The one transcript set I could scan had no case. |
| C6 plain stagnates, hybrid broke ceiling | REFUTED | n=1 per arm with different seeds. The hybrid "break" is a depth-1 `inversion` of CONSTITUTION.md, which no hybrid organ produced. A plain run (matter-1) also broke its ceiling. |

## C1. "2+ of last 10 commits -> ~8x likelier to be fixed within 8 (held-out); 8 of 8 soups evolved streak>=2"

What holds:
- The temporal order is correct. Features are read from `past` before the commit is appended (primordial.py:107-140). The split takes the older 70% of events as train (primordial.py:355-357).
- The base rate and the fired rate come from the same population: `judge` uses `base_test` over the test mask (primordial.py:204-205, 220-224).
- I recomputed `streak>=2` alone on the test split: 226 fires, 32 troubled (14.2%) against a base of 1.51%. That is a point lift of 9.4x, or 6.8x using the Wilson lower bound. The "~8x" figure is the Wilson-lb lift of single organisms (for example `loethtul`, future lift_lb 8.04 in soup-*.json). It is not a point estimate.

What breaks:
1. **It predicts re-editing, not fixes (busy-file confound).** On the same events I swapped the label to "file touched by ANY commit within 8":
   - Test: the any-touch base is 8.1% and streak>=2 is 56.2%, a lift of 6.9x. The fix-label lift is 9.4x.
   - Conditional on the file being touched again, P(fix) is 18.6% at base and 25.2% for streak>=2, only 1.35x. Train: 16.8% against 20.6%, 1.23x.
   - So roughly 6.9 of the 9.4x is "this file will be edited again soon". The fix-specific part is about 1.3x.
   - In the repo's wording ("likelier to be touched by a fix") the claim is literally true. But it is framed as a fix or risk signal, and `matter.py`'s rootstock comment calls it "get fixed 8x more".
2. **Direct circularity is small.** In test, 24 of 226 streak>=2 events are themselves inside fix commits, and only 3 of those are troubled. Dropping all fix-commit events leaves 29/202 (14.4%) against a base of 1.43%. So a fix's own aftermath is not the driver; point 1 is.
3. **The positives are few and clustered.** In test, the 32 troubled streak>=2 fires sit in 16 commits and 19 files. For mizueth (C3) it is 24 fires from 12 commits, labelled by 7 distinct fix commits. The Wilson bound treats events as independent, so the effective n is about 7 to 16, not 226.
4. **The fix label is loose.**
   - The FIX regex (primordial.py:66) has 136 of 1,432 commits matching. 19 of those match only on wrong, broken, restore, undo or put back.
   - 35 are review, pass or round commits. Examples: "gentle: second-pass fixes to the runner", "what the third pass found wrong", "frugal: review fixes".
   - These are iterative passes of one work burst, which is exactly what a streak also detects.
5. **"8 of 8 independent" is not independent.**
   - Every soup reads the same git history; only the seed differs.
   - 6 of the 8 runs have the identical top organism (`added>=1 & NOT msg~test & NOT since_fix>=40`, future 208/11).
   - `streak>=2` is one of the 299 atoms, so random spawning samples it many times over 12k organisms (ever_lived 12602).
   - soup-3 and soup-4 carry it in only 3 of 60 heads.
   - Re-finding the strongest single atom on one dataset is one finding, not eight.
6. **Minor leaks.**
   - The cut splits commit 868 down the middle, so one commit has events in both train and test.
   - 3,354 train events have label windows that reach into test-period commits. That affects selection, not the reported test numbers.
   - The test set is also reused: 8 or more runs × 60 heads are all judged on the same held-out 30%, and the session picks among BORN heads after seeing them. That turns the "held-out" figures into selected-on-test figures.

## C2. "Newest 300 commits: P(next | 2+ of last 10) = 9.2% vs base 0.57%, lift 16x"

- It reproduces: `w_streak(commits[-300:])` gives p_hot 0.0926, p_base 0.0056, lift 16.5.
- **The base is from a different population.** `p_base` is |next commit| / |universe of all 1,886 files ever touched in the 300 commits> (wonders.py:286-303).
  - That includes files not yet created or already deleted at time t, and files untouched for hundreds of commits.
  - A like-for-like base uses files in the last-10 window with 1 touch: 1.06% hit the next commit, against 9.26% for 2+. That is a lift of **8.7x**, not 16x.
- **It is not about fixes at all.** The label is "in the next commit". Restricted to next commits that are fix-like, the rate is 0.78% (2+) against 0.13% (1).
- wonders.md item 10 says this "holds" the soup's fix finding and that the soup's 8x is just "a different base-rate definition". In fact it is a different outcome as well as a different base. It confirms recency of editing (point 1 of C1), not fix-proneness.

## C3. "mizueth (added>=4 & streak>=2): held-out 136 fires, 24 followed by a fix (18% vs 1.5%)"

- The numbers match soup-41.json: future 136/24, base future 0.0149. I recomputed 138/24 on the current history.
- **The hatched hook does not implement its DNA.**
  - births/mizueth.py `facts()` (lines 27-38) never computes `streak` or `added`.
  - `holds()` returns None for an unknown feature (line 43), and None "does not block" (lines 61-63).
  - So the hook fires on every edit and prints "followed by a fix ... 18% ... (base 1%)" for any file. I ran it:
    `echo '{"tool_input":{"file_path":".../LICENSE"}}' | python3 -B births/mizueth.py` prints the mizueth warning. The same happens for README.md and for a nonexistent path.
  - Its message also says base 1%, but the measured base is 1.5%.
- The evidence is thin. The 24 troubled fires come from 12 commits and **7** fix commits. 5 of the 7 are review or pass commits ("review fixes", "second-pass fixes", "found wrong"). 14 files are involved, with top files under workshop/lab/gentle/.
- mizueth was picked from 8 runs' heads after their held-out scores were known.

## C4. "Relative churn AUC 0.30 vs absolute 0.74, so the column was removed from watch.churn"

- The numbers reproduce: `w_churn(commits[-400:], lines)` gives 824 files, 27 positives, rel 0.304, abs 0.736.
- **Nothing was removed.**
  - `git log -S rel` on watch_churn.py and grepping each version (9edb060b, 0351b732, 82e91abe) find no relative-churn column ever.
  - Commit 2b30dedd only *adds* the comment at watch_churn.py:95-96.
  - watch.churn ranks by commits × current lines, which is not the "absolute churn" (lines added + deleted) that scored 0.74.
- **"Worse than chance" is a misreading.** AUC 0.30 is a strong signal with the sign flipped: −relative churn scores 0.696. The column would be informative with the sign reversed.
- **Leak or confound.**
  - `sizes` is line counts read *now*, after the test window (wonders.py:323). Current size alone predicts the fix label at AUC **0.842**, better than absolute churn.
  - Relative churn is churn / size, so its inversion is mostly the size effect.
  - Absolute churn against "touched by any test commit" is 0.506. Its 0.74 against fixes therefore rides on size and file kind, not churn.
  - 27 positives is a small sample.

## C5. "claims.files now catches a reply citing path:N past the end of an existing file, and this is useful"

- The mechanics hold.
  - `past_end` is at loadout/checks/claims/claims.files/claims_files.py:60-76, and `--selftest` prints `CLAIMS.FILES OK`.
  - My probe (/tmp/kc/c.py, 3-line a.py) flags `a.py:4`, `./a.py:40` and `dir/a.py:40`. It passes `a.py:3` and `a.py:3:9`.
- Gaps:
  - A range whose end is past the file (`a.py:2-9`) passes, because only the start is checked.
  - Unbackticked `a.py:40`, `a.py#L40` and `` `a.py` line 40 `` pass.
  - Extensionless files (`README:9`) pass.
  - **A false positive blocks correct replies** that cite a pointer into an older version ("before my trim it was `a.py:400`" is sent back).
  - A path that exists in a different repo or worktree is judged against this checkout's file.
- "Useful" has no evidence: no bench rows and no failure frequency. I scanned every assistant text in this project's transcripts: 58 texts, 1 backticked path:N pointer, 0 flagged. The claim of usefulness is unmeasured.

## C6. "Plain matter soup stagnates (best flat 12 generations) while the hybrid broke its ceiling"

- It is literally true for the two files:
  - matter-13 (plain, seed 13) stays at 0.393 for all 12 generations.
  - matter-14 (hybrid, seed 14) is 0.392 for 9 generations, then 0.414.
- **n=1 per arm, different seeds.** That is a confound, not a comparison.
- **The plain soup does break its ceiling on another seed.** matter-1.json (no `--hybrid`) goes from 0.3935 to **0.4059** at generation 7.
- **The hybrid's record is not a hybrid product.** The matter-14 champion `arikami` is op `inversion`, lineage gen **1**, roots `['constitution']`: a single-step mutation of food that existed from the start.
  - None of the four hybrid organs (immune memory, oscillator, cut-off feed, rootstock) is in its lineage.
  - matter-11 (hybrid) is the same story: its champion is `inversion` gen 1 of `constitution`.
- Every champion in matter-1, 7, 11, 13 and 14 is a gen-1 child. The "ceiling" is whichever depth-1 child the brood happened to sample, so a late jump is sampling luck.
- Also, the hybrid's immune memory changes fitness itself (antibody penalty, matter.py:527-528). Its "best" is therefore not on the same scale as the plain soup's.
