# The prompt I wrote for myself (2026-12-18), from Max's asks in this session

## What Max wants and needs (my reading, checked against his words)

- **Less usage at the same or better quality**: tokens, weekly limits. "If its a cost and not a savings then it needs
  to go asap."
- **Measured, not claimed**: "objectively useful things that literally improve GHM by noticeable or measurable
  amounts. Any amount that is measurable will do."
- **Nothing wasted**: "Do not waste or abandon any work we have done." Findings go into GHM or Claude's memory,
  "always".
- **The best things on by default**: "make sure GHM is using the best things it can for its defaults."
- **Creative, novel and persistent**: a first build that fails is not the end of the idea; mutate and retry it.
- **Range and automation**: more GHM can do, and less Max has to do by hand.

## The prompt

> Work in the burst-note worktree; merge into the session branch and push after each kept piece. For each idea:
> name its measuring stick first (a bench arm, a replay, a byte count, a selftest that fails without it). Build the
> smallest version that extends an existing GHM file. Measure before and after on the same stick. If better, keep
> it, ship its copies (loadout/ and .claude/), and add a ledger row. If worse, drop it, record it in rejected.jsonl,
> and mutate it once before giving up on the idea. Save every finding to memory/. Make sure the best-measured piece
> is the default; where a default is a measured cost, take it out. `VERIFY OK` before each push. Order: (1)
> defaults vs measurements, (2) the session's own waste (hooks speaking on pasted text, tool output, start
> text), (3) the burst ideas from this session's 76-setting list that a shell can set and a bench can measure,
> cheapest first.
