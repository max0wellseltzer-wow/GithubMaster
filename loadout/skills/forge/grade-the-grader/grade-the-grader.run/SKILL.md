---
name: grade-the-grader-run
description: "Proves a skill's tests by running them: each assertion must fail without the skill and pass on a good answer. Use before trusting a skill-creator benchmark, after new evals, or asked if a skill beats none."
---

# Grade the grader (run)

The rule, from GithubMaster's bench (`benchGHM.py --keep` / `--refs`): a grade must fail on the untouched
case and pass with the reference answer. A grade that passes both is blind. A grade that fails both is broken.
Review without running first with `grade-the-grader-static` - it is cheaper.

## What you need per case

- **baseline output**: a run of the prompt without the skill. In a skill-creator workspace this is
  `iteration-N/<case>/without_skill/outputs/`. If there is none, make it: run the prompt in a subagent that is
  told not to use the skill.
- **reference output**: an answer known to be right. Write it by hand, or take a with-skill output that the
  user has checked and approved. Save it as `evals/<case>/reference/` (not read by the CLI).

## Steps

1. For each case, grade the **baseline** output against every assertion. Write pass/fail plus evidence for
   each, exactly as a skill-creator grader would (`grading.json` shape: text, passed, evidence).
2. Grade the **reference** output against every assertion the same way.
3. Sort every assertion into one of four boxes:

| baseline | reference | box | meaning |
|---|---|---|---|
| fail | pass | **KEEPS** | the assertion tells good from no skill. Keep it. |
| pass | pass | **BLIND** | passes without the skill. Make it stricter. |
| fail | fail | **BROKEN** | nothing passes it. The assertion or the reference is wrong. |
| pass | fail | **BACKWARDS** | it rewards the wrong answer. Fix now. |

4. A case where no assertion KEEPS cannot separate the skill from no skill. Mark the case **USELESS**.
5. Write the report, then propose fixes. Ask before editing the graders.

## Report shape

```
CASE <name>: KEEPS <k> | BLIND <b> | BROKEN <x> | BACKWARDS <w>   case: OK | USELESS
  BLIND    <grader file>: baseline passed because <evidence>. Stricter: <new text>
  BROKEN   <grader file>: reference failed because <evidence>. Fix: <assertion or reference>
...
TOTAL: <k> of <n> assertions keep. Benchmark trustworthy: yes | no (<why>)
```

Say "no" to trustworthy when more than a quarter of the assertions are BLIND, or any case is USELESS.
Grade from the outputs and evidence only, never from what the skill was meant to do.

## When

Prove a skill's tests by running them - every assertion must FAIL on a run without the skill (or on the untouched input) and PASS on a known good answer. Catches tests that pass no matter what and tests nothing could pass. Use before trusting a skill-creator benchmark, after writing new evals, or when deciding whether a skill really beats no skill. Needs a baseline run and a reference answer for each case.
