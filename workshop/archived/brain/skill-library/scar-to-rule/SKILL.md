---
name: scar-to-rule
description: Turn the errata record into rules that have mechanisms - count failure classes, find themes that cross projects, and list mistakes fixed in words only (no test, guard or commit), which tend to come back. Use when rewriting design rules, after a run of mistakes, when Max asks why something keeps happening, or weekly.
---

# scar-to-rule

Design rules v3 (2026-10-12) was built by hand from the transcripts and errata. Its finding: a rule without a mechanism
does not survive a long run (the heredoc ban failed 24+ times as a sentence). This skill makes that analysis repeatable.

## Run
```
python ~/.claude/skills/scar-to-rule/scripts/scars.py C:\Autotrade --min 5 [--since 2026-10-10] > scars.md
```
It reads every `<project>/errata.md` and prints: entries per failure class (with and without a mechanism), words that
recur across at least two projects (themes), and every entry fixed in words only.

First real run (2026-10-13): **146 entries from 7 projects; 52 fixed in words only.** Biggest classes TEST-GAP 34,
TRUST 18, PLATFORM 17, DATA 13. 26 entries carry no class: the early ones from before the class rule (10-04/05).
Cross-project themes: data, time, chain, **windows (22 entries in 6 projects)**, trust, live, passed/green.

## Turn the output into rules
1. Take one cluster (a class, or a theme word with its entries). Read the entries, not the count.
2. Write the candidate rule in one sentence, then its **mechanism**: the test, guard, hook, check or script that makes
   breaking it fail loudly. No mechanism, no rule - put it on a "wishes" list instead and say so.
3. Cite the incidents (project + E-number) as the rule's "earned" line, as design rules v3 does.
4. For each words-only entry still relevant: build the missing mechanism (a test that fails on the old bug), or mark it
   obsolete with the reason. Do not edit the errata entry (append-only); add a new entry if the fix is new.
5. Re-run monthly: a class that keeps growing despite its rule means the mechanism is not biting.

## Limits (say them when reporting)
"Mechanism" is detected from words (test_..., guard, hook, check, sweep, scanner, a commit sha, "now refuses"). An
entry can name a check that does not exist any more, or describe a real mechanism in other words. It is a lens for
choosing what to read, not a verdict. Tests: `scripts/test_scars.py` (4 tests, 9 of 9 planted bugs caught).
Stdlib-only check on synthetic errata in a temp dir: `python scripts/scars.py --selftest`.

Append to C:\Users\Max\.claude\skills\scar-to-rule\SKILL.md (candidate #57, scar-themes-lexicon).
Tool: copy scar-to-rule__scar_themes.py to C:\Users\Max\.claude\skills\scar-to-rule\scripts\scar_themes.py
----------------------------------------------------------------------------------------------------------------------

## Real themes, correction chains and invented classes: scar_themes.py (added 2026-10-16)
scars.py's themes are bag-of-words: on 2026-10-16 its top cross-project "themes" included bars, commit, rule and
chain, and the layer-4 mining saw "left", "item", "against", "names", "ring" rank as themes. A curated lexicon of
24 named themes (regexes; override with `--lexicon file.json`) says what the scars are ABOUT. Two more lenses:
correction chains (the same thing fixed again) and classes nobody registered.
```
python scripts/scar_themes.py C:\Autotrade [--min-chain 3] [--classes TEST-GAP,TRUST,...] [--json]
python scripts/scar_themes.py --selftest       # 10 PASS lines
```
Real run 2026-10-16: 265 entries in 12 projects, 27 with no class. Themes by project reach: windows-only 41
entries in 10 projects, linux-ci/mypy 16 in 9, guard/hook false blocks 23 in 8, mutation survivors 22 in 8,
concurrency/lock 18 in 7. Correction chains (>= 3): tv-tests E6 -> E8 -> E18 -> E19 - the bridge stamp fixed four
times; with `--min-chain 2` ten pairs more (tv-screener E77 -> E79, tv-forge E23 -> E36, ...). Unregistered
classes: CLAIM (tv-tests E17), LOGIC (tv-screener E58), PROSE-BEFORE-NUMBER (tv-blend E1), TEST (tv-blend E6),
WRONG-COUNT (tv-blend E2) - the class list is not enforced; the 27 unclassified still wait on
ERRATA_CLASS_PROPOSAL_2026-10-07.md (an open question for Max, not a skill).
How a chain is found: the later entry cites the earlier id IN THE SAME SENTENCE as a correction word (correct,
wrong, again, fix, made, but, lost, regress...), and the sentence is not id bookkeeping (renumbered, drafted as).
The first draft chained tv-screener E61..E76 through landing-renumber notes; that is why the bookkeeping filter
exists. A chain of 3+ is a field with no written contract: give it one (time-semantics-contract for times).
Theme matching ignores the [CLASS] tag, so [TEST-GAP] does not count as the theme "gap".
Planted 6, caught 6 (class tags matched as themes; any citation counted; renumber notes counted; `## E3` headings
missed; forward citations allowed; registered classes listed as unregistered).

## Rank by cost, not by count (scripts/scar_cost.py)

Tool: copy `scar-to-rule__scar_cost.py` to `scar-to-rule/scripts/scar_cost.py` (stdlib, `--selftest` 8/8,
planted 6, caught 6).

scars.py counts entries per class. A class can have few entries and still be expensive, because each entry needed
several follow-up commits, or the fix took days. Mining layer 11 (2026-10-16) had to estimate cost from three
separate records (transcripts, git and errata), because no single record carries it. scar_cost.py joins every errata
entry to the commits that name it: same project, the E-id as a whole word in the subject, and root commits prefixed
`<project>:` count too. It then reports, per entry and per class, the follow-up commits, the days from the entry's
date to the first fix, and the hours from the first fix to the last.

```
git log --all --format="<repo>%x09%h%x09%cI%x09%s" > gitlog.tsv     # once per repo, concatenated; "." = root
python scripts/scar_cost.py C:\Autotrade --gitlog gitlog.tsv --top 8
```

First run (2026-10-16, 264 entries, 1,181 commits): 103 commits name an entry, and 188 entries have no commit
naming them. Ranked by cost, the order is TEST-GAP 29 commits / 96 h, TRUST 19 / 93 h, PLATFORM 11, DATA 8, TIME 7.
TIME (7 entries) outranks CONTRACT (23 entries, 5 commits). The costliest single entries were tv-tests/E20
(7 commits over 23 h) and tv-tests/E4 (3 commits over 58 h).

Limits: errata dates are days, so "days to fix" is day-grained. A commit that fixes an entry without naming its
E-id is invisible, so treat "no commit" as "not named", not "not fixed". Rank rule candidates by cost first and by
count second.
