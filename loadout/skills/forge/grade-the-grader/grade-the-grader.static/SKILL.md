---
name: grade-the-grader-static
description: Reviews skill eval assertions for weak checks without running anything, and rewrites each. Use when evals are drafted, before a benchmark, or a skill scoring 100 percent seems too easy.
---

# Grade the grader (static)

A test that passes whatever the skill does proves nothing. This review reads the assertions and catches weak
ones before any tokens are spent running them. To prove each assertion by real runs, use
`grade-the-grader-run`.

## Steps

1. Find the tests. In a skill folder they are `evals/<case>/graders/*.md` with `case.yaml` and `prompt.md`
   (older skills: `evals/evals.json`). Read them all.
2. For each assertion, ask the six questions below. Mark each one it fails.
3. Write the report, then a rewrite of each weak assertion.
4. Ask the user before changing the files.

## The six questions

| # | Weak if | Example of weak | Stronger |
|---|---|---|---|
| 1 | a plain Claude with no skill would pass it | "The answer mentions the commit" | "Names commit `abc123` as the first bad one" |
| 2 | it only checks that something exists | "A report file is created" | "report.md states 3 failing tests by name" |
| 3 | it has no number or exact string where one is possible | "The total is correct" | "States a total of 693.5" |
| 4 | a grader cannot check it from the output or transcript | "The skill was helpful" | "Ends with one line starting `VERDICT:`" |
| 5 | it checks the steps, not the result, when only the result matters | "Runs grep first" | (drop it, unless the order is the point) |
| 6 | it repeats another assertion | two graders both check the verdict line | (merge them) |

Also check each case as a whole:
- Does at least one assertion fail when the skill is missing? If none does, the case cannot tell the skill
  from no skill. Say so.
- Does the prompt leak the answer? (e.g. the prompt names the expected commit)
- Is the expected outcome in `case.yaml` the same as what the graders check?

## Report shape

```
CASE <name>: <n> assertions, <k> weak, separates skill from no skill: yes | no | unsure
  <file>: weak by #<question numbers> - <one line why>
     rewrite: <the stronger assertion>
...
SUMMARY: <k> of <n> weak. Worst case: <name>. Fix first: <file>.
```

Never mark an assertion weak without saying which question it fails and why.

## When

Review the test assertions of a skill (skill-creator evals, graders, case.yaml) for weak checks before any run - assertions that would pass without the skill, that only check a file exists, that a model cannot verify, or that two graders duplicate. Use after drafting evals for a skill, before running a benchmark, or when a skill scores 100 percent and that seems too easy. Reads only, runs nothing, rewrites each weak assertion.
