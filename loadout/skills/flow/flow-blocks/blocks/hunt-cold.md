---
name: hunt-cold
kind: check
does: A fresh reader hunts the review copy, not knowing which bugs are planted.
out: FOUND.json
skill: code-review, silent-failure-hunter
cost: 4
---
Give this step to a helper started clean (the Agent tool, or a new session): it gets the lines below and nothing you know.

> The file's own text and selftest may contradict its code: that is a clue, and you may use it, but do not run it.
> Read the one file in {dir}/review/ and nothing else in this repo: no git history, no other copy, no `sealed` folder. Some of its bugs may be
> planted, some may be real. For each thing that is wrong, say the line and what goes wrong for which input. Use `code-review` and
> `silent-failure-hunter`. Write {dir}/FOUND.json: [{"line": 12, "why": "..."}]. Only what you would bet on: a list of every line counts as nothing.
