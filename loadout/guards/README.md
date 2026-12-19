# loadout/guards: hooks that refuse or warn

Each folder is one guard (`bigwrite`, `secrets`, `mainpush`, `envdump`, `layout`, ...). Inside: `<guard>.<variant>/` with the hook code and `install.py`.
Guards stop an action. Reporting only is `../checks/`.
List of every piece: `workshop/maps/PIECES.md` (generated, not committed: `python -B workshop/bench/mapGHM.py` writes it if missing).
