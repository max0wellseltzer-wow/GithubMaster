---
name: foreign-skill-compare
description: Compare skills found outside (a GitHub repo's skill list, an awesome-list, a search result, a colleague's folder) against our own library and grade each COVERED / PARTIAL / NEW with its nearest local skills, before anything is installed. Use this whenever Max asks to find other people's skills, research skills on GitHub, "find me the most helpful skills", whether we already have something like X, or before pulling any third-party skill or skill pack into the library; also when offering our skills to someone, to see what they already have. Ships foreign_compare.py (offline). Pairs with skill-finder, novelty-meter, foreign-advice-triage, terms-reader and staged-secret-scan.
---

# foreign-skill-compare

On 2026-10-20 a deep search for other people's trading, falsification and receipt skills found about twenty
candidates. Read against the library, nearly all were already here under other names (preregister ~ pre-register,
falsifiable-tests ~ plant-the-bug, a Brier journal ~ calibration-check); the genuinely new ones were two. That reading
was done by eye. This tool does the first pass by word overlap so the eye is spent on the PARTIAL and NEW rows. Outside
skills do arrive: 7 K-Dense picks on 2026-10-23 and 511 scientist personas from one repo on 2026-10-27 (each folder's
SOURCE.txt names it). Run this before the next pull, not after.

foreign-advice-triage is the sibling for another AI's advice about packages, data sources and setup steps (it reads
the source registry and the installed packages); this one is for skills.

## Procedure
1. **Collect the outside skills as lines** `name: one-line description` in a text file (copy from the README, the
   search result, or the SKILL.md frontmatter). Keep the source URL in a `# comment` line above each block.
2. **Run** (offline; it never fetches):
   ```
   python ~/.claude/skills/foreign-skill-compare/foreign_compare.py foreign.txt
   python ~/.claude/skills/foreign-skill-compare/foreign_compare.py foreign.txt C:\Autotrade\.claude\skills --top 5
   ```
3. **Read the grades as leads, not verdicts.** The score is containment: the share of the outside skill's content
   words that a local skill's name + description also contain. COVERED (>= 0.5): open both SKILL.md files and confirm;
   the usual outcome is "ours already does this, plus a selftest". PARTIAL (>= 0.25): the nearest local skill shares
   the idea; decide whether the outside one adds a mechanism worth grafting, and if so graft the mechanism, not the
   folder. NEW: nothing nearby; now the real questions start.
4. **Before any NEW skill enters the library:** read its code (not its README claims), check its licence, run
   staged-secret-scan and hook-preflight on it, and give it a selftest with a known-bad case like every other skill
   here. An outside skill with no way to fail does not count until it has one.
5. **Report with the counts line** the tool prints and the handful of PARTIAL/NEW rows with what you decided for each.

## Why containment, and what it misses
- Jaccard was tried first and graded everything NEW, because a 560-char local description swamps a one-line outside
  one. Re-checked on 2026-10-29 on the 1,215-skill library with an 8-line sample: novelty-meter `--library` (word-shingle
  Jaccard) scored every line 0.01-0.09, near nothing; containment put pbo-overfit, kelly-sizing and trapsetter /
  plant-the-bug in front for the three close copies and graded the Slack-GIF and brand-guidelines skills NEW.
- The 511 doc-only personas have long, general descriptions, so they turn up as nearest for unrelated outside skills
  (vlsi-chip-design-engineer 0.14 for a Slack GIF maker). A low score with a persona as nearest is NEW.
- It compares words, so the same job in other vocabulary can grade PARTIAL or NEW. Plurals are cut naively: in that
  sample "preregister ... hypotheses" met pre-register's "hypothesis" nowhere and graded PARTIAL 0.40 on noise
  neighbours (predict-then-run, fork-audit), pre-register ranked 60th. Read every PARTIAL row; the nearest-skill column
  points where to look, and nothing here sees quality, maintenance or whether the claims are true.
- Thresholds are printed on every run so a grade can be re-derived. They were set on the 2026-10-20 sample of five
  (preregister COVERED 0.57, falsifiable-tests COVERED 0.50, forecast-scaffold NEW 0.22, skill-receipts PARTIAL 0.30 on
  noise neighbours, a film-making skill PARTIAL 0.29 on "style" and "model" alone). Five cases cannot place a
  threshold; say so when quoting a grade.
- The same tool answers the reverse question for sharing: run it with their list as the library root to see which of
  ours they lack.

```
python ~/.claude/skills/foreign-skill-compare/foreign_compare.py --selftest   # 5/5
```
