---
name: residual-printed
description: Print the residual between expected and observed instead of writing that it matches. Use this whenever a report says agrees, matches or consistent.
---

# residual-printed

1. Find each sentence saying two numbers agree with `grep -rnEi "\b(agrees?|matches|consistent)\b" . --include=*.md | head -20`.
2. Write a one-line script, such as `python -c "a=2.0;b=1.98;print(a,b,a-b)"`, that prints both numbers and their difference, using the real pair from each sentence.
3. Add the printed residual and tolerance to the report.
4. Keep only the digits the error certifies, rounding the value to the error's first significant digit.

Parents: fugue-verifier (compare every common key) x metrology-scientist (uncertainty budget) x VERIFY

Status: Method using protocol-kit's commands; not yet tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
