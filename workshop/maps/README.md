# workshop/maps: every map of GHM, in one place

Nobody has to open these. `maps.base` (in `keel`, through `moments.base`) reads the repo's own files and these notes, and hands
Claude the few lines that fit, at the moment they fit. Code makes the maps again by itself when GHM changes.

| Map | What it says | Made by |
|---|---|---|
| `PIECES.md` | every piece and where it is | `mapGHM.py`, in the background at a session's start; never committed |
| `WAKES.tsv` | when each piece wakes and what it touches, read from a real install of it in a throwaway folder | the same; never committed |
| `ATLAS.html` | the pieces and how they join, as a page for a person | the same; committed |
| `IDEAS.md` | 33 ideas behind GHM in plain words, each with the files that hold it (from the Gamify study map) | by hand; `mapGHM.py` faults a path that is gone |
| `BEST.md` | the best seven or more of each domain, what put each there, and how well its own test holds it | by hand; `mapGHM.py` faults a path that is gone |
| `LEVERS.tsv`, `FACTORS.md` | every Claude Code setting that moves cost, and what GHM does with it | `factorsGHM.py` |
| `ASKED.md` | what was asked for, and which pieces answer it | by hand |
| `DEEPER.md` | the long README sections (doctor, clinic, proof, walls, sessions) | by hand |
| `pictures/` | GHM drawn by its own tools: `ecg.html` (nurseGHM --chart), `tree-of-life.svg` (lineageGHM svg) | on demand; never tracked |
| `domains/` | the domains that are not pieces: GHM modular (workstation, game mode, builds), and games and fun things | by hand, one card each |
| `HOMES.txt` | where each kind of record lives and its name rule; the layout guard and the commit gate hold it | by hand |
| `../agents/reports/` | what each bounded agent did, one page an agent, with what it left and why; read before starting on the same subject | the agents |

Kept elsewhere on purpose: graphify's graph of a repo (`graphify-out/`, never committed) and the map `maps.base` answers from
(`ghm-maps.db` in the git folder). Both are rebuilt from the files, for whatever repo GHM is installed in.

    python -B workshop/bench/mapGHM.py --stale   # which maps are behind; exit 1 when one is
    python -B workshop/bench/mapGHM.py --all     # make every one again, about 30 seconds

`../bench/PROOF.md`: what has been tested, how, what it found, what is still open. Read before testing.
