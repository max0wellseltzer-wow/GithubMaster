# ghm2: the same `ghm`, rebuilt inside

ghm2 prints exactly what `ghm` promises in CONTRACT.md, from new code with a new shape. The old door
(`loadout/ghmGHM.py`) is a thin door into ~30 separate tools; ghm2 is one engine plus a registry of verbs.

    python ghm2/ghm.py <command> ...       any command in CONTRACT.md
    python -B ghm2/bench/surface2.py       proof: the 50 surface snapshots, run against ghm2 (SURFACE2 HOLDS)

| Folder | Holds |
|---|---|
| `ghm.py` | the door: loads every verb, dispatches one |
| `engine/` | the parts verbs share: `place` (where things are), `registry` (verbs), `ledger` (tracked workspaces, owner), `catalog` (stacks, pieces, lineups, plans), `fitter` (runs installers), `programs` and `tools` (what pieces need on this PC), `health` (the doctor), `rehearsal` (uninstall), `buttons` (chains, clinic), `ledgerbook` (usage, pulse), `history` (almanac, fortune), `fleet`, `spells`, `api`, `sandbox` (play), `server` (serve) |
| `verbs/` | one module per family: `basics`, `fit`, `health`, `buttons`, `records`, `doors` |
| `bench/` | `surface2.py` |

What ghm2 still runs from `loadout/` as content, not as engine: each piece's `install.py`, the starts (`new`),
`presets/presetGHM.py` (`preset`), the switchboard piece's own script (`context`), the clinicians (`clinic`),
and the piece SDK (`settings_merge`, `hookkit`). Hooks that pieces install still name loadout's tools
(doctor, ready, chain start).

Differences from the old door, none pinned by the surface: no packaged home copy (`setup` points at the clone),
`update` is git pull or pip/uv only, the ready banner does not animate, the old tools' `--selftest` modes are
not rebuilt.
