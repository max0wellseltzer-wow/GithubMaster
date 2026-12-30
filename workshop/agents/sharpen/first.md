Sharpen the guards' selftests. Measured now:
{{BEFORE}}

Targets:
{{TARGETS}}
Caps: {{CAPS}}. Report: {{REPORT}}.

What I already found (forged.py at 7ee64536: 178 s, 273 of 336 faults noticed in 42 scripts, mute caught 42 of 42).
Weakest first:
- guard.running 3/8: early 80, and/or 87, early 101, compare 142, and/or 241.
- guard.worktree 4/8: compare 76 (twice), number 69, and/or 117.
- 5/8: assay.order, sweep.hookfiles, breaker.trip, guard.fence, guard.forcepush, guard.rmroot.
- 6/8: claims.answers, claims.deeds, claims.flow, claims.tests, dusk.promises, guard.seal, nap.links, rebuild.judge,
  guard.curlpipe, guard.shortcut, herdr.verbs, paidfuse.fuse.
- 7/8: envdump.refuse (compare 214), guard.frozen (and/or 69), mainpush.refuse (and/or 369).
The numbers are line numbers in each piece's live file. Start with guard.running and guard.worktree: they are in the
stack safe, which foolproof builds on.
