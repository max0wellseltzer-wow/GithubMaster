---
name: write-will
kind: carry
does: Describe the module so well that it could be written again from the description alone.
out: WILL.md
skill: crafting-effective-readmes, comment-analyzer, wait-what
gate: works resurrection will
cost: 3
---
Round {round}. Last time: {last}. From round 2, what the tests asked and the words did not say is in the newest {dir}/GAPS-*.md.

Write {dir}/WILL.md about `{module}`: what it is for, every name the outside uses with its arguments and what comes back, exact messages, file
formats, limits and defaults, what it does on bad input, and why where the why decides something. Words, tables, examples of input and
output: never its code. It may be {share} percent as long as the module at most. From round 2, add what the gaps show was never said, as a rule and not as an answer to one test.
`crafting-effective-readmes` for the shape, `wait-what` for the reader who was not there.
