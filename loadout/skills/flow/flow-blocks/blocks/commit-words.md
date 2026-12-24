---
name: commit-words
kind: carry
does: Write the commit or pull request text from the diff, not from memory.
out: MESSAGE.md
skill: commit-work, changelog-automation
gate: works clean_diff words
cost: 1
---
Read `git diff` once more, then write {dir}/MESSAGE.md with `commit-work`: a first line of 72 characters or fewer that says what a user
of the code will notice, then what and why. If the repo keeps a changelog, add its line (`changelog-automation`).
The gate refuses a file the diff does not touch, and a big file the message never mentions. Do not commit: the owner does.
