---
name: claim
kind: carry
does: Tell other sessions what this one is building (act=claim), or that it has stopped (act=release).
in: goal
out:
cost: 1
---
Goal: {goal}. Act: {act}.

Two sessions built one ticket twice on 2026-11-24; a claim prevents it. In GithubMaster:
`python -B workshop/bench/claimGHM.py claim "<the goal, a few words>" --session <id> --branch <branch>`, or
`python -B workshop/bench/claimGHM.py release "<the same words>" --session <id>`
(`claim` is refused when another session holds it fresh: then stop and tell the owner who holds it). Commit
and push the board change, since only what is pushed is shared. In a repo without claimGHM: note "no claim
board" and go on. The note: the claim line, or why none.
