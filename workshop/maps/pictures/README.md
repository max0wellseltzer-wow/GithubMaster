# workshop/maps/pictures

<!-- home: written from workshop/maps/HOMES.txt by loadout/guards/layout/guard.py --homes-write. Change HOMES.txt, then run that; never edit inside this block -->
What lives here: pictures GHM draws of itself (nurseGHM --chart: ecg.html; lineageGHM svg: tree-of-life.svg), rebuilt on demand, never tracked (.gitignore).
Name rule: NAME.html, NAME.svg. The layout guard refuses any other new name here; the commit gate faults a tracked one.
<!-- /home -->

Draw them (each file is one page, no script, no fetch, light or dark):

    python -B loadout/nurseGHM.py . --chart            # ecg.html: sparklines of the vital signs, and the learning curves
    python -B workshop/bench/lineageGHM.py svg         # tree-of-life.svg: every loadout piece, born to died or moved
