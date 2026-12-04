# Recipe: make a piece reachable

**Use it:** after you build a piece, and now and then for the whole repo.
**Why:** a piece in no stack and no preset only installs by its own `install.py`; nobody finds it with one command.
`python -B workshop/build/lookGHM.py unused` lists them (50 on 2026-11-28).

## Steps

1. `python -B workshop/build/lookGHM.py unused`: each piece no stack and no preset names, with what it is.
2. For each: is it a lever a way of working needs? Then add its name to the stack it belongs with
   (`loadout/stacks/<name>.txt`, one line) or to a preset's `pieces` as an experiment
   (`makeGHM.py preset <new> "..." --from <old>`, then add it; recipe vary-a-preset.md).
3. Is it a tool run by hand, not a lever (a check, a report)? Leave it out of stacks; it is reachable as a command.
   Say so in its docstring so the next session does not ask again.
4. A stack changed: `python -B workshop/bench/benchGHM.py --stacks <name>`, then the gate.
