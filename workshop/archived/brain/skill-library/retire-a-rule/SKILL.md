---
name: retire-a-rule
description: "Remove or replace a decision row or rule everywhere it lives - DECISIONS.md, root and project CLAUDE files, skills (repo and home), memory notes - by listing every reference first and sorting it into DEFINITION, CITE, OTHER-NUMBERING (a submodule's own D70, a draft or was-number), RUNTIME-STRING (a string a test may pin) and APPEND-ONLY (errata, prompts - history), then editing only the true citations, deleting the row only when Max ordered it. Term mode (term_sweep.py OLD NEW) counts a renamed concept per repo at origin, LIVE text vs HISTORY. Use this whenever Max says remove, delete, drop, retire, replace or supersede a decision or rule (remove D70, D159 replaces D87), whenever Max lifts, overrides or switches on something a rule banned (Kraken back on, override the rulings), when a term is renamed (design rules become design hints), and before claiming a rule is gone. Pairs with literal-execution, decision-renumber, question-not-ruling and rules-binding-audit."
---
# retire-a-rule

## The problem (2026-10-15)
Max: "remove D70 now". The session ran `git grep D70`, edited CLAUDE.md, CLAUDE_COMPONENTS.md and running-guard's
SKILL.md, and the memory index by sed - but wrote D160 *superseding* D70 instead of deleting the row. Max: "so no
D70?", then "I told you to delete it goofy", then "you not taking me more literally is causing me more work". Along
the way the only test hit turned out to be tv-lens's own draft number ("its D70 is main's D93"), which must NOT be
edited. D159 replacing D87 went the same way the same day. Two kinds of slip: doing a softer verb than the one
ordered, and a grep that cannot tell main's D70 from another numbering space's D70.

## Procedure
1. **Read the verb.** "Remove/delete D70" = the row goes (literal-execution; a rule that restrains Claude from editing
   the decision log does not bind Max's explicit order - Max, 10-15: "we can edit the decision log we just can't have
   you doing it unless commanded by me in a very specific way"). "Replace/supersede" = a new row that says so; the old
   row stays. A question ("should we drop D70?") is not an order (question-not-ruling).
2. **List every reference** across every place a rule lives:
   `python rule_refs.py D70 <repo> <home>/.claude/skills <home>/.claude/projects/<project>/memory --main <repo> --skip maxwellsPersonalnotes`
3. **Edit by kind:** DEFINITION - delete (ordered) or leave (superseded); CITE - rewrite to the replacement rule or
   remove the clause; OTHER-NUMBERING - leave alone; RUNTIME-STRING - leave, unless code and its test change together
   on purpose; APPEND-ONLY - never rewrite history, a correction is a new entry.
4. **Rerun the listing.** Only OTHER-NUMBERING, RUNTIME-STRING and APPEND-ONLY may remain (plus DEFINITION when the
   order was "replace").
5. **Report in one line per kind**, quoting Max's order, and land by name (land-a-change; writer-pen first).

## The tool
```
python rule_refs.py D87 C:/Autotrade/plans C:/Users/Max/.claude/skills --main C:/Autotrade
CITE             .../decision-renumber/SKILL.md:10  eager-cray's branch still said D87-D89; ...
OTHER-NUMBERING  .../plan_versions/....md:263  > | B1 | D78 (was D87): downgrade DESIGN_RULES_v2 rule 5 ...
SUMMARY APPEND-ONLY=1 CITE=231 DEFINITION=1 OTHER-NUMBERING=91 total=324
python rule_refs.py --selftest
```
A file's numbering space is the nearest folder above it holding a DECISIONS.md; if that is not `--main`, its hits are
OTHER-NUMBERING. In .py files the tokenizer separates comments and docstrings (CITE) from runtime strings. `--skip`
prunes a folder so it is never read (use it for maxwellsPersonalnotes). Matching is exact: D700, D7 and D70a are not
D70. The tool only reads.

Real run 2026-10-16 (D87 over plans/ and the home skills, read-only): 324 hits, most of them plan drafts and plan
versions; many CITEs in plans/from_cloud_branches are really cloud drafts with their own D87 - the heuristic cannot
know that without a DECISIONS.md in that folder, so read the CITE list before editing. Selftest 5/5. Planted 2,
caught 2 (prefix matching that counts D700; runtime strings reported as citations).

Pairs with literal-execution, decision-renumber, question-not-ruling, rules-binding-audit and safe-bulk-edit.

## Code sites of a rule: one table, one change set, one test (candidate #68, added 2026-10-16)

rule_refs.py lists where a rule is MENTIONED; this section is about where it is ENFORCED in code. D70 ("no
exchange-API price pulls") went into code in three repos, was reverted in tv-screener 8f6ec32, tv-core bc838b8 and
tv-forward f288f99 (2026-10-10 12:25), lifted again as "D71: lift D70" in three more commits (17:48-17:56), then
retired as D160 (10-15): six code commits across three repos for one rule, plus docs (c85fb70 "Correct the docs").
Max: "change D70 immediately, actually delete all our design rules". Nobody had the list of code sites, so each
change hunted them again.

Tool: `rule_sites.py` goes beside rule_refs.py. Before a rule touches code, `record` its code sites into one
RULE_SITES.json; `retire` / `lift` print the whole change set; `check` (run it from one test per repo, naming the
rule) fails on SITE-LOST (a listed site stopped citing it), UNLISTED (new code cites it outside the table) and
CAME-BACK (a retired rule is cited again - atavism-check's question, for rules).
```
python rule_sites.py record D74 --table RULE_SITES.json --root C:\Autotrade\tv-screener --root C:\Autotrade\tv-harvest
SITE D74 tv-harvest/harvest/archives.py ... SITE D74 tv-screener/tests/test_terms_refused.py       (6 sites, 2026-10-16)
python rule_sites.py check --table RULE_SITES.json --root C:\Autotrade\tv-screener --root C:\Autotrade\tv-core --root C:\Autotrade\tv-forward
0 finding(s)          # D70 marked retired: no code in the three reverted repos cites it any more (exit 0, ~11 s)
```
Code = .py/.toml/.ps1/.bat/.sh/.cfg/.ini/.yaml/.yml; .md and append-only records are rule_refs.py's job. Writes only
the table. Proof: selftest 10/10; planted 6, caught 4 first, the survivors (single-repo check of an active rule; the
refusal message) got tests, then 6 of 6.

## Term mode: a renamed concept, not a numbered row (added 2026-10-24)

A rule can be a TERM with no row to delete: "design rules" became "design hints" (D180, 2026-10-21). The session
swept text across repos by hand (L7895-8213) and asked whether everything should change; Max (L8213): "nope, just
the parts that still effect the future need to be rewritten need to be changed from design rules to design hints".
So rewrite LIVE text only - CLAUDE files, skills, code, current plans - and leave history alone.

1. `git fetch` in the root and every submodule (the tool never fetches).
2. `python term_sweep.py "design rules" "design hints" --root C:\Autotrade` - per repo at origin/<default branch>
   (root plus every .gitmodules path), counts sorted into LIVE (rewrite these), BRIDGE (a live line that already
   names NEW, such as "the design rules are now DESIGN HINTS" - usually keep) and HISTORY (plans/archive and any
   archive/, SESSION_DUMPS/, rescued/, MAX_PROMPTS*, *.jsonl, errata*, progress*.txt, *.bak, and DECISIONS*.md table
   rows - never rewritten). `--list` shows every LIVE line, `--history REGEX` adds a path to HISTORY, `--check`
   exits 1 while LIVE remains.
3. Read the LIVE list before editing: an agent transcript under plans/ (agents_unpushed) is history even though the
   path rule cannot know it - add it with `--history`.
4. Rewrite in a clone per repo, land, rerun: LIVE should fall, NEW rise. Then run skill-sync-audit (the home and repo
   copies of a skill both carry the term).

Real run 2026-10-24, read-only, C:\Autotrade (26 s):
```
.              origin/main 4421b80 2026-10-24  LIVE=70   (files 43) BRIDGE=17  HISTORY=26   NEW=55
tv-core        origin/master fb8f439 2026-10-24  LIVE=0    (files 0) BRIDGE=3   HISTORY=0    NEW=3
SUMMARY 'design rules' -> 'design hints': repos=12 LIVE=70 in 43 files, BRIDGE=36 (live lines that already name NEW), HISTORY=26 (leave), NEW=79; read at origin, nothing fetched or edited
```
Top root LIVE files: .claude/skills/blocker-provenance/blocker_lint.py (5 lines) and two plans/tv_blend_v3_raw/
agents_unpushed transcripts (history in fact: step 3). Every submodule's design-rules lines are BRIDGE lines.
Selftest 10/10 (temp git repos with bare origins; planted: an unpushed worktree edit must not be counted, a .bak and
a D row must land in HISTORY).

## Lifting a ban: "Max lifts / overrides / switches on X"
A lift is a retirement too. D182/D183 (2026-10-22, Kraken back on) took three rounds: code and the ban-test file in
tv-screener (k_screener.py), the shared CLAUDE block in tv-core, then the root and project CLAUDE files
(k_claude.py run on three clones at L10473 and again on two more files at L10549). Do it in one pass:
`rule_refs.py D74` for the row's citations, `rule_sites.py` for code sites, `term_sweep.py "scripted Kraken" ...`
for the wording, and tests-json-registrar's `retire-file` for the ban-test file. Then rerun all three.

Scars:
- 2026-10-21 (max-24, L7895-8213): "design rules" swept by hand with no per-repo count; Max had to say which parts.
- 2026-10-22 (max-24, L10473-10549): the Kraken lift needed three rounds of CLAUDE.md edits because no listing of
  every place came first.
