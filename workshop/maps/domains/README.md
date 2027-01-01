# workshop/maps/domains: GHM's domains that are not pieces

<!-- home: written from workshop/maps/HOMES.txt by loadout/guards/layout/guard.py --homes-write. Change HOMES.txt, then run that; never edit inside this block -->
What lives here: GHM's domains that are not pieces, a folder each and a card for everything in them.
Name rule: folder modular/, folder fun/. The layout guard refuses any other new name here; the commit gate faults a tracked one.

- fun/: the games and fun things domain: every other game, and things that are only fun
- modular/: the GHM modular domain: the workstation, its game mode, and what people build there
<!-- /home -->

Max, 2026-12-31: "The ghm modular workstation and game mode shall be a domain of ghm in its own right. All other games
and useless but fun items you or me want ghm to map will be a another separate domain"

To put something on the map: one card, `<domain>/<name>.md`. The first line is `# Name: what it is`, then `- where:` and
`- play:`. Then run `python -S -B loadout/guards/layout/guard.py --homes-write` (the index in each README) and
`python -B workshop/bench/atlasGHM.py` (the picture, `../ATLAS.html`). Things built in GHM modular need no card: each is
a file in `apps/modular/builds/`, and the atlas reads that folder.
This repo is public: a card for something private says that it is private and gives no link.

