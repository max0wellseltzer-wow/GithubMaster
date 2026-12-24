---
name: kill-survivors
kind: do
does: Write tests that catch the bugs the suite slept through.
in: SURVIVORS.json, last
skill: python-testing-patterns, brittle-test-audit, tdd
cost: 3
---
Round {round}. The gate said: {last}. The bugs: {dir}/SURVIVORS.json.

For each one ask what a user would see if it were real, and test that (`python-testing-patterns`): a boundary, a wrong answer, an error
that never came. Never pin how the code is written: line numbers, order, private names (`brittle-test-audit`).
A bug that truly changes nothing anyone can see goes in {dir}/EQUIVALENT.json as {"<id>": "<why>"}; at most half may.
The code under test is locked. If it is wrong, that is a real bug: tell the owner and use `red-lock`.
