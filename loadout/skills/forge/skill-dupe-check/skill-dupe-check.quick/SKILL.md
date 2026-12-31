---
name: skill-dupe-check-quick
description: Checks by name and description whether a skill already does the job (EXISTS, EXTEND or NEW). Use on "make a skill for X", "turn this into a skill", skill-creator, or before writing a SKILL.md.
---

# Skill dupe check (quick)

A new skill that redoes an old one costs twice: two listings on every request, and two copies that drift apart.
This check runs before any draft is written. It reads names and descriptions only. For a check that also reads
skill bodies and the code graph, use `skill-dupe-check-deep`.

## Steps

1. Write the job of the wanted skill in one line of plain words, e.g. "find the commit that broke a test".
   Pick 3 to 6 key words from it.
2. List the skills that are already installed, and read their names and descriptions:
   ```bash
   for d in .claude/skills ~/.claude/skills; do
     find "$d" -name SKILL.md 2>/dev/null | while read -r f; do
       printf '%s | %s\n' "$f" "$(grep -m1 '^description:' "$f" | cut -c14-140)"
     done
   done
   ```
3. Search GithubMaster's catalogue of skills that are not installed:
   ```bash
   python {{GHM}}/loadout/skillsGHM.py list | grep -iE "<word1>|<word2>|<word3>"
   ```
4. Search the large skill library (about 2,500 custom skills plus vetted found ones), if librarian is there:
   ```bash
   python {{GHM}}/.claude/skills/librarian/find.py -n 10 <word1> <word2> <word3>
   ```
   If it says the library is missing, write "library: not searched" in the answer. Do not guess.
5. For each hit, ask one question: does it do the same job for the same kind of input? Synonyms count
   ("bisect" and "first bad commit" are the same job).
6. Give the verdict.

## Verdict, always in this shape

```
VERDICT: EXISTS | EXTEND | NEW
job:      <the one-line job>
closest:  <skill name> - <path> - <why it is or is not the same job>
also:     <up to 2 more near hits, or none>
searched: installed, catalogue, library (or "library: not searched")
next:     <exact next step>
```

- **EXISTS**: a skill does this job. Next step: use it by name. Do not make a new one.
- **EXTEND**: a skill does most of it. Next step: add a section or a variant to that skill.
- **NEW**: nothing close. Next step: go on to skill-creator (or `idea-card-write` first).

When two hits tie, name both and let the user choose. Never say NEW without having run steps 2 and 3.

## When

Before making a new skill, check in about a minute whether one already does the job, by name and description only. Use whenever someone says "make a skill for X", "turn this into a skill", or runs skill-creator, and before writing any new SKILL.md. Answers EXISTS, EXTEND or NEW, with the skill to use.
