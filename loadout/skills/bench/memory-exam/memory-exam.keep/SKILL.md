---
name: memory-exam-keep
description: "Checks a question sheet is honest: each grade fails on the committed repo and passes with its reference solution. Use before running an exam or arm test, or after a sheet or patch changes. No session, no tokens."
---

# Memory exam (keep check)

A grade that passes the untouched repo is blind; a grade that fails the reference is broken. This check runs
each build question's grade twice, with no model: once on the repo as committed (must be WRONG), once with the
reference patch applied (must be RIGHT). A sheet that fails this gives no receipt.

## Cost

None. No session starts. It runs the grades in throwaway copies.

## Steps

1. Find the sheet and its reference patches. A build question's reference is `reference/<id>.patch` beside the sheet.
   The wide task's sheet is `workshop/vaults/wayfinder/first-whole-preset/read-task/wide-exam.toml` with
   `reference/wide-four.patch` beside it in the same folder tree.
2. Run the check:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --exam <repo> --questions <sheet.toml> --keep
   ```
   `<repo>` is any repo the sheet was written for; the bench works in its own copy.
3. Read each question's line: the untouched grade must be WRONG and the reference grade RIGHT.
4. A question that is BLIND (passes untouched) or BROKEN (fails the reference): report it and do not use the sheet until it is fixed.
5. Check the same with the bench's refs mode if you have a sheet's reference patches separate from the sheet:
   `benchGHM.py --refs <sheet.toml>` (no session, no tokens).

## Report

```
SHEET:    <sheet>
KEEPS:    <n> questions pass both checks
BLIND:    <question>, or none
BROKEN:   <question>, or none
TRUST:    yes | no (<why>)
```

## Rules

- Never fix a grade by changing the reference to match the answer. The reference is the known-right answer.
- A sheet that is not kept cannot give a receipt for any arm.

## When

Check that a question sheet's build questions are honest before any model sits it - each grade must fail on the repo as committed and pass with its reference solution. Use before running any exam or arm test, or after a sheet or its reference patches change. No session, no tokens.
