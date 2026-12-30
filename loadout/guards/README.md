# loadout/guards: hooks that refuse or warn

Each folder is one guard (`bigwrite`, `secrets`, `mainpush`, `envdump`, `layout`, ...). Inside: `<guard>.<variant>/` with the hook code and `install.py`.
A guard reads one shell: it starts with `ev = kit.as_bash(ev)`, which hands it Bash, PowerShell and Monitor calls in the same
words, so wire it on `Bash|PowerShell|Monitor`. It refuses only what does real harm, asks where the owner may want it, lets the
rest through, and says how to go on. Both halves are checked: `python -B workshop/bench/vaccineGHM.py --everyday`.
Guards stop an action. Reporting only is `../checks/`.
List of every piece: `workshop/maps/PIECES.md` (generated, not committed: `python -B workshop/bench/mapGHM.py` writes it if missing).
