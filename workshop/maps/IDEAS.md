# The ideas GithubMaster is built from, and the files that hold each

Joined from the Gamify ghm project's study map (2026-12-25), which wrote these for a person learning GHM. The map hooks
(`loadout/kits/find/maps/maps.base`) read this page: a request said in these words finds the file. `mapGHM.py --selftest` fails when a path here is gone.

| idea | in plain words | held in |
|---|---|---|
| workspace | a folder Claude sessions work in, tracked and set up by ghm | `loadout/ghmGHM.py` |
| piece | one small part that adds one thing to a workspace | `loadout/settings_merge.py`, `workshop/build/makeGHM.py` |
| hook | a small program Claude Code runs by itself at a certain moment | `loadout/kits/hookkit.py`, `loadout/hookd/hookd.py` |
| settings file | the switchboard where hooks and permission rules are plugged in | `loadout/settings_merge.py`, `loadout/kits/limit/switchboard/switchboard.base` |
| guard | reads an act before it happens and answers refuse, ask or nothing | `loadout/guards/layout/guard.py`, `loadout/guards/dupes/dupes.graph` |
| gate | the list of commands that must pass before a session may end | `loadout/checks/gate/gate.base`, `loadout/checks/gate/gate.still` |
| stack | a named list of pieces, installed together | `loadout/applyGHM.py` |
| preset | a whole way of working: pieces, limits and steps, chosen and measured together | `loadout/presets/presetGHM.py`, `loadout/presets/everywhereGHM.py` |
| install | prints a plan, runs each piece's installer, writes down what it did | `loadout/applyGHM.py` |
| uninstall | taking GHM out: removes only what it wrote, and saves a copy first | `loadout/mirrorGHM.py` |
| doctor | says whether installed pieces are present, current and really running | `loadout/doctorGHM.py` |
| the ghm command | one door to every tool | `loadout/ghmGHM.py`, `loadout/hearGHM.py` |
| buttons, chain | a named list of ghm commands that run in order | `loadout/chainGHM.py` |
| bench | where pieces are proved: do they stack, and are they worth it | `workshop/bench/benchGHM.py` |
| exam, arm and run | the same questions, asked under different setups | `workshop/bench/armsGHM.py`, `workshop/bench/sheetsGHM.py` |
| cost per right answer | the bench's price: total cost divided by the number of right answers | `workshop/bench/nextGHM.py` |
| a change is a bet | say what you expect before you change a piece; the next run settles it | `workshop/bench/evolveGHM.py` |
| every mistake becomes a test | a real mistake is replayed on the bench until it cannot happen again | `workshop/bench/vaccineGHM.py`, `workshop/bench/minerGHM.py` |
| breeding presets | new presets are mixed from the winners, then have to win again | `workshop/build/breedGHM.py`, `workshop/bench/soupGHM.py` |
| the best default | the one bar a preset clears to be the default | `workshop/bench/crownGHM.py` |
| rent | every word a session carries is paid for again on every turn | `loadout/usageGHM.py` |
| context and compaction | what Claude has in view, and what is lost when it fills up and is summed up | `loadout/kits/remember/compact/compact.base` |
| prompt cache | a discount on text Claude has already read, lost if the text changes or goes cold | `loadout/kits/limit/cache/cache.freeze` |
| memory between sessions | a new session knows nothing; what it should know must be in files | `loadout/kits/remember/memory/memory.base`, `loadout/kits/remember/packet/packet.state` |
| the owner's words win | your newest correction outranks the rules of any piece | `loadout/kits/remember/keel/keel.os` |
| claims are checked | saying "tests pass" is no evidence, the run is | `loadout/checks/claims/claims.tests` |
| how pieces talk | they share no memory: one writes a file, another reads it | `workshop/bench/blocksGHM.py`, `workshop/bench/metabolismGHM.py` |
| one folder, one writer | two sessions in one folder overwrite each other, so each gets its own copy | `loadout/guards/guard/guard.worktree` |
| helpers | a session hands part of the work to a second Claude | `loadout/kits/limit/subagents/subagents.base` |
| skill | a page of instructions Claude reads when a task calls for it | `loadout/skillsGHM.py` |
| flow | a job drawn as steps, some done by code and some by Claude | `workshop/build/flowGHM.py` |
| moments | a piece sleeps until the moment it is good for | `loadout/kits/reflex/moments/moments.base` |
| constitution | the rules GHM holds true, each tied to the code that enforces it | `CONSTITUTION.md`, `workshop/bench/checkupGHM.py` |
