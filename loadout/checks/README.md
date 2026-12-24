# loadout/checks: programs that look and report

Each folder is one check family (`dupes`, `docs`, `claims`, `sweep`, `rebuild`, `review`, `doctor`, ...). Inside: `<family>.<variant>/` with the code and `install.py`.
They only read and report. They do not block. Blocking is `../guards/`.
List of every piece: `workshop/maps/PIECES.md` (generated, not committed: `python -B workshop/bench/mapGHM.py` writes it if missing).
