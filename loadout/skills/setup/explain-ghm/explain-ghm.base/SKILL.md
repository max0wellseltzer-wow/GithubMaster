---
name: explain-ghm
description: Give a new session or person a one-page tour of GHM from CONTRACT.md and the stacks, instead of reading READMEs. Use for "what is GHM", "how do I use GHM", or onboarding.
---

# explain-ghm

`G` = `ghm` or `python -B {{GHM}}/loadout/ghmGHM.py`.

```bash
$G contract | grep -E '^#|^\| `ghm'          # the commands, one row each
$G api stacks | python -c "import json,sys;[print(s['name'],'-',s['for'][:90]) for s in json.load(sys.stdin)]"
python -B {{GHM}}/workshop/bench/fulluseGHM.py   # what is used now
```

Write one page: what GHM is (pieces that set up a workspace, a bench that proves they stack), the 8 commands a user
needs first (init, apply, doctor, clinic, pulse, usage, brief, chain), the stacks one line each, and today's fulluse
score. No file reads beyond these outputs.
