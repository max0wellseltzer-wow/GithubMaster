---
name: settled-versus-decisions
description: Cross-check answers in brain/_sleep/settled.tsv with DECISIONS.md rulings. Use this whenever Max asks if a settled item contradicts a decision.
---

# settled-versus-decisions

1. Run `awk -F'\t' '!/^#/{print $1 "\t" $5}' brain/_sleep/settled.tsv` to read the note column, for example "design rules is dead because we use design hints".
2. Run `grep -i -E 'design (rules|hints)' DECISIONS.md | cut -d'|' -f2 | sort -u` to list the matching D numbers.
3. Say whether the settled answer agrees with each D ruling. DECISIONS.md wins when they differ.

Parents: rules-binding-audit (what binds what) x cross-cutting-check (ordering) x S1 hunt the mismatch

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
