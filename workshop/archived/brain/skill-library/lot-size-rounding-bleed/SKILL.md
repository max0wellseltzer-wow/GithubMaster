---
name: lot-size-rounding-bleed
description: Measures how rounding an order to the exchange lot and price step changes the intended position, per asset. Use this whenever tiny positions are sized, as with the 50 dollar order cap.
---

# lot-size-rounding-bleed

1. Run `grep -n -i -E "round|step|lot|def " tv-exec/exec/stepmath.py` for the rounding rules, then `grep -n -i -E "order|max_" tv-exec/limits.toml` for the order cap.
2. For several assets compute the size from a fixed dollar amount, round with stepmath, and print the dollar error.
3. Flag assets where rounding changes the position by more than one percent.
4. Tell Max which assets are too coarse at that cap.

Parents: position-sizer (size from a return history) x kelly-sizing (growth-optimal bet) x VERIFY-instrument-validity-domain

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 1). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
