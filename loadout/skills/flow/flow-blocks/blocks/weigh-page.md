---
name: weigh-page
kind: check
does: Weigh the rules page every session reads, and seal every fact and order in it.
out: FACTS.json
skill: token-usage-guide
run: works lean_start weigh
cost: 0
---
The runner does this one: {dir}/FACTS.json holds each name, path and command the page gives, and each line that orders or forbids.
