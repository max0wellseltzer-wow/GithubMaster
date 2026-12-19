---
name: bench-it
description: Give a new or changed GHM piece its proof before it joins a stack - selftest, install clash check with the target stack, then a paired or leave-one-out verdict. Use before adding a piece to any stack.
---

# bench-it

From {{GHM}}, in this order (stop at the first failure and report it):

```bash
python -B loadout/<piece>/install.py --selftest                          # must print OK
python -B workshop/bench/benchGHM.py --stack <stack's pieces...> <piece>  # installs in order: "holds"?
python -B workshop/bench/checkupGHM.py                                    # no new fault naming the piece
python -B workshop/bench/receiptsGHM.py | grep <piece-name>                # standing now
```

A quality verdict costs tokens: `benchGHM.py --exam <repo> --questions FILE --arm <preset> --arm <preset>~<piece>`
(leave-one-out, see ab-arms-quick); ask before spending. Verdict line:
`<piece>: selftest OK | stack holds | standing <word> | next: <join stack | bench exam | fix>`.
Never run `benchGHM.py --map` or edit stacks yourself; hand the line to whoever wires stacks.
