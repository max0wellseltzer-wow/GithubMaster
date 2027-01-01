# loadout/kits: small tools, by group

Path: `loadout/kits/<group>/<thing>/<thing>.<variant>/`. Groups: `find` (read less), `shrink` (shorter output), `remember` (state across sessions), `limit` (spend/use caps), `test` (bug hunting), `watch` (repo over time), `guide` (plain words), `mirror` (rules for non-Claude agents), `reflex` (code answers in place of the model: no model tokens), `loom` (glue between GHM, Deck and graphify: `bridge` GHM findings, memory, pulse, rejected ledger and handoffs sent to Deck once each, `factory` an issue becomes a proved PR: the issue is the job, `ghm away` the worker, `ship.py` the delivery; its guide is `loadout/kits/loom/factory/README.md`), `hive` (Haiku bots that read in place of the session, each licensed by an exam).
Full table: `README.md` at repo root, 'The kit groups'.
Shared helper: `hookkit.py`. Find a kit by name alone, e.g. `rtk.base`.
Install one: `python loadout/kits/<group>/<thing>/<thing>.<variant>/install.py <repo>`.
