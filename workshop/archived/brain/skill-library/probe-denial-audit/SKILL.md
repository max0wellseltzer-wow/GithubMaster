---
name: probe-denial-audit
description: Check whether the permission checker, not the thing being tested, made headless probe runs differ - groups `claude -p` transcripts by their first prompt, counts each run's denials by kind (compound command, $() subexpression, loop, UNC path, pwsh parse timeout, unverifiable variable or .NET call, hook block, auto-mode classifier, user or missing grant, protected path) and marks each group CLEAN, EVEN or UNEVEN, where UNEVEN means the runs were not given the same chances and their comparison is contaminated; `shape` checks a planned command for the same traps before a probe uses it. Use this whenever you compare repeated or A/B probe runs of one prompt, read results from settings-probe or a prompt experiment, plan commands for a headless run, or see "requires approval", "contains subexpressions", "UNC path" or "pwsh timed out" in a probe transcript. Pairs with settings-probe, deny-list-advisor and fewer-permission-prompts.
---

# probe-denial-audit

## The problem
Of the 51 small transcripts in ~/.claude/projects/C--Autotrade (2026-10-27), 41 are headless runs that repeat ten
prompts 4 or 5 times each. The checker denied a different set of commands in different runs of the same prompt:
for "proceed with reading and comprehending the entire written code" one run had 0 denials and the others had 1 or 2;
for "status" one run hit a cmdlet-parameter denial and the other three hit compound-command denials. A difference in
the answers can be the denial, not the arm being compared.

## Procedure
1. `python -I denial_audit.py audit [DIR ...]` (default the C--Autotrade transcripts, files up to 2000 KB;
   `--max-kb` to change). Each group prints its verdict and every run as `sid:count(kinds)`.
2. CLEAN or EVEN: the runs met the same checker, so compare them. UNEVEN: name the group as contaminated, and
   re-run it with commands that cannot be denied before drawing a conclusion.
3. Before a probe: `python -I denial_audit.py shape "<command>"` lists each trap with the plain alternative
   (usually one `python script.py` call). Exit 0 means plain.

## Proof
`--selftest` 9/9 PASS (compound, UNC and parse-timeout texts classified; scan reads prompt and denial; denied vs
clean run is UNEVEN; same denials is EVEN; shape flags `;` plus `$()`, passes `python tools/status.py --short`,
flags a UNC path). Real run 2026-10-27 over C--Autotrade: 10 groups - 7 UNEVEN, 1 EVEN, 2 CLEAN (the two research
prompts). The kind table was built from every distinct denial text in that folder.

## Limits
A group is "the same first prompt", not a recorded arm label, so two different experiments that start with the
same words are merged. EVEN compares the set of kinds, not counts. `shape` is a regex guess at the checker; the
checker itself is the truth (settings-probe asks it).
