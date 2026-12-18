---
name: brace-audit
description: Audit Deck braces with deck lace uptake - which are on but never acted, which earned saves - and propose keep or turn off for each, with Max's yes before any change.
---

# brace-audit

```bash
deck lace uptake --days 30          # "never used: N braces that are on (...)"
deck lace                           # each brace: ON/OFF, acts, saved, what it does
```

For each brace that is on: KEEP if it acted or saved, or guards a rare risk (secrets, egress, injection: keep these
even at 0 acts); else PROPOSE OFF. Print a table `brace | acts | saved | verdict | why`.
Turning one off is `deck lace off NAME`: only after Max says yes, one per name, then re-run `deck lace uptake`.
If the window holds 0 sessions, say "too little evidence" and change nothing.
