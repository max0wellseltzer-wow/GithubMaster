---
name: hapax-commands
description: Read every shell command typed across all session transcripts as a corpus of command SHAPES - clauses split at shell separators, pipe filters and here-doc bodies dropped, strings, paths, numbers and hashes masked but script names kept - and report the hapax share (shapes typed once), the Zipf slope of the rank-frequency curve, and the automation candidates, shapes repeated in several sessions, tagged SKILL-TOOL when they already run a script that lives in the skill library or HAND when they are still typed by hand. Use this whenever Max asks what work keeps being done by hand, wants to mine transcripts for the next skill to build, asks whether the skills are actually used across sessions, or a mining pass is about to count repeated commands one regex at a time. Pairs with transcript-miner, tacit-knowledge and skill-finder.
---
# hapax-commands

[IMAGINED] The pitch: corpus linguistics. A hapax legomenon is a word that occurs once in a text; the share of
hapaxes and the Zipf slope say how much of a vocabulary is one-off invention versus routine. A session's
"vocabulary" is its shell commands: the routine ones are where skills should be.

[REAL] The mechanism and the first measurement. The unnamed-skill mining pass of 2026-10-16
(unbuilt/UNNAMED_FOUND.md) counted repeated hand work one regex family at a time (mine_tx.py's 24 hand-written
signatures). This tool counts every command shape at once. Full run (184 transcripts with subagents): 30,235
command clauses, 8,717 distinct shapes, 63% hapax, Zipf slope -0.83. 167 shapes recur in 4+ sessions and 10+
times and ALL 167 are HAND-typed - e.g. `python -m tv_core.writer status` (269 x, 6 sessions), `writer release`
(132 x), `writer claim` (127 x), `git log --oneline N` (594 x). Skill tools are called often but each inside one
session (skill_health.py 70 x in one session); none reaches 4 sessions yet. The first run listed pipe filters
(`head N` 3,338 x) and here-doc bodies (`EOF`, `from pathlib import Path`) as top "commands"; both are now dropped.

## Procedure
1. Run on the projects folder with `--sub` and `--skills-root` (the global skills folder) so adopted tools are
   tagged.
2. Read the hapax share and slope as context (a slope near -1 is ordinary Zipf; a high hapax share means most
   commands are one-off investigation).
3. Read the HAND candidates: each recurring shape is a skill or a thin wrapper to consider; check skill-finder
   first - a SKILL-TOOL that should be used but appears as HAND is a discoverability problem, not a missing tool.
4. Rerun after skills land to see shapes move from HAND to SKILL-TOOL.

## Tool
```
python hapax.py --root C:\Users\Max\.claude\projects\C--Users-Max --sub --skills-root C:\Users\Max\.claude\skills --min-sessions 4
  hapax-commands: 30235 command clauses, 8717 distinct shapes, hapax 5528 (63%), Zipf slope -0.83
    167 shapes repeated in >= 4 sessions and >= 10 times; 167 still HAND-typed
       594 x   5 sessions  HAND        git log --oneline N
       269 x   6 sessions  HAND        python -m tv_core.writer status
python hapax.py --root ROOT --min-sessions 1 --min-count 5 --json
python hapax.py --selftest        # 11 PASS lines, SELFTEST OK
```
Shapes carry no strings or paths, so nothing secret can print.

## Closest live skill and why this differs
Metaphor gate: BUILD; finder top hit numbers-pass 0.16. transcript-miner digests one session's calls into
one-line descriptions; tacit-knowledge finds actions a log repeats that no rule mentions; heaps-saturation fits
vocabulary growth. None normalises shell commands into shapes across all sessions and tags which recurring
shapes are already served by a library tool.

## Proof
Selftest 11/11. Planted 9, caught 9 (quotes not masked; pipe filters kept; here-doc bodies kept; script name lost;
grep of a script counted as running it; session spread not required, shapes seen twice counted as hapax and Zipf
on unsorted counts - those three first SURVIVED and got their own checks; non-shell tools counted).

## Provenance
skill-foundry dry run 2026-10-16: `hapax-commands: PASSES ALL GATES (dry run - nothing created)` (top finder hit
numbers-pass norm 0.16). [REAL: unbuilt/UNNAMED_FOUND.md - repeated hand commands counted by regex]
[IMAGINED: hapax legomena / Zipf framing]

Pairs with transcript-miner, tacit-knowledge, skill-finder, heaps-saturation, transcript-grep.
