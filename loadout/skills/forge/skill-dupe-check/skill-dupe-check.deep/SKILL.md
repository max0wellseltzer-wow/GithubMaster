---
name: skill-dupe-check-deep
description: "Thorough check that nothing already does a job: skill bodies, hooks, guards and code graph; EXISTS, EXTEND, WRAP or NEW. Use for a big new skill, when the quick check found near misses, or it may exist as a hook or script."
---

# Skill dupe check (deep)

The quick check (`skill-dupe-check-quick`) compares names and descriptions. Jobs hide under other words, and a
job is often already done by a hook or a script that no skill wraps yet. This check finds those too.

## Steps

1. Run every step of `skill-dupe-check-quick` first (installed skills, catalogue, library). Keep its hits.
2. Write the job as **input -> action -> output**, e.g. "a failing command -> binary search over commits ->
   the first bad commit".
3. Search the pieces of GithubMaster (hooks, guards, checks, kits). A piece that does the job means the
   skill should **wrap** it, not rebuild it:
   ```bash
   grep -inE "<word1>|<word2>" {{GHM}}/workshop/maps/PIECES.md | head -20
   ```
4. Search the code, if the repo has a code graph:
   ```bash
   graphify query "<the input -> action -> output line>" --budget 600
   ```
   With no graph, use `grep -rilE "<word1>|<word2>" --include=*.py .` instead.
5. Open the SKILL.md (or the script's docstring) of the best 3 hits. For each, write:
   - same input? yes / no
   - same action? yes / no
   - same output? yes / no
6. Give the verdict.

## Verdict

```
VERDICT: EXISTS | EXTEND | WRAP | NEW
job:      <input> -> <action> -> <output>
hits:     <name> (<path>): input yes/no, action yes/no, output yes/no
          ... up to 3
pieces:   <piece or script that already does the action, or none>
searched: installed, catalogue, library, PIECES.md, graph (say which were missing)
next:     <exact next step>
```

- **EXISTS**: all three yes for one hit. Use it.
- **EXTEND**: two of three yes. Add a section or a variant to that skill.
- **WRAP**: a piece or script does the action, but no skill calls it. The new skill must call it and must
  not re-implement it. Name the command it will call.
- **NEW**: no hit has more than one yes.

Do not stop at the first hit. A job can be split across two skills; then say so and name both.

## When

Thorough check, before building a new skill or tool, that nothing already does the job - reads the bodies of the closest skills, the workspace pieces (hooks, guards, checks) and the code graph, not just names. Use for a big or costly new skill, when the quick check found near misses, or when the job may already exist as a hook or script instead of a skill. Answers EXISTS, EXTEND, WRAP or NEW with evidence.
