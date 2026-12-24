---
name: settle-loan
kind: decide
does: Did it earn its place? Keep it typed only, or send it home.
in: USED.md
exits: kept, returned
skill: skill-shelf
run: works skill_loan settle
cost: 0
---
The runner does this one. Exit kept: the result shows and the page was really used. Exit returned: it went back to the library, and nothing is left behind.
