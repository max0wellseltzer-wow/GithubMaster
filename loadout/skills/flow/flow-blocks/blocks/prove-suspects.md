---
name: prove-suspects
kind: check
does: Show each suspect on the real file, or clear it.
out: PROVED.json, TALLY.json
skill: prove-then-fix, source-labels
gate: works planted_liar tally
cost: 3
---
The key said: {last}. Suspects: {dir}/SUSPECTS.json (lines of the review copy; the real file is `{target}`).
For each, {dir}/PROVED.json: {"line": 12, "repro": "<command on the real file>", "shows": "<what it prints that is wrong>",
"should": "<what a right file would print>"}, or
{"line": 12, "not": "<why it is no bug>"}. No suspects: write []. The gate runs every repro in a copy, and once more with the file
taken away: a command that says the words itself proves nothing. Then it says how many more bugs that easy to see are likely left.
