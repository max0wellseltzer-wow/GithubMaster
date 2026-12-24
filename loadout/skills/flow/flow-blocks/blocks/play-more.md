---
name: play-more
kind: decide
does: Play again (more), the last round found nothing new worth fixing (none), or two rounds fixed nothing (stuck).
in: findings.md
out:
exits: more, none, stuck
cost: 1
---
Round {round}. Last step: {last}.

Read the newest round's lines in {dir}/findings.md.
- **more**: it found a fault or friction that is ours, new, and fixable this session. The next round fixes the
  `next` line first, then plays again with the people who found things.
- **none**: no new fault or friction that is ours (repeats and `not ours` do not count). Play has stopped paying.
- **stuck**: the same fault showed up after two fixes; it goes to the owner with both transcripts.
