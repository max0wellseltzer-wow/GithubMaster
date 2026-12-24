---
name: settle-forecast
kind: decide
does: Open the future: was the forecast better than plain habit?
in: FORECAST.json
out: SCORE.json
exits: beat, lost
run: works prophecy settle
cost: 0
---
The runner does this one. Exit beat: closer to what happened than each file's own habit and than a coin. Exit lost: it was not, and that is
worth knowing before a plan leans on it. With back=0 the commits have not come yet: the run stops here,
sealed, and `flow.py next --again` settles it when they have.
