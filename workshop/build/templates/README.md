# Templates

What `../makeGHM.py` fills in. Each `{{WORD}}` is replaced; every `TODO` is left for the session to fill.
Do not copy these by hand: run makeGHM.py, which also refuses a taken name and prints the steps that follow.

| File | Becomes | Made by |
|---|---|---|
| `install_kit.py.tmpl` + `hook.py.tmpl` | a hook piece: a two-line install.py and `<thing>_<variant>.py` on `loadout/kits/hookkit.py` | `makeGHM.py piece ... --hook <events>` |
| `prompt.txt.tmpl` | printed, not written: the message that starts a new session on one ticket | `makeGHM.py prompt` |
| `install.py.tmpl` | `loadout/<kind>/.../<thing>.<variant>/install.py`: a piece that refuses until filled in | `makeGHM.py piece` |
| `stack.txt.tmpl` | `loadout/stacks/<name>.txt` | `makeGHM.py stack` |
| `preset.json.tmpl` | `loadout/presets/experiments/<family>/<name>.json` | `makeGHM.py preset` |
| `MAP.md.tmpl` | `workshop/vaults/wayfinder/<slug>/MAP.md` | `makeGHM.py map` |
| `ticket.md.tmpl` | `workshop/vaults/wayfinder/<map>/NN-<slug>.md` | `makeGHM.py ticket` |
| `workflow.js.tmpl` | `.claude/workflows/<name>.js`: a workflow script that fails `flowGHM.py check` until filled in (shape fan-verify) | `makeGHM.py flow` |
| `workflow.<shape>.js.tmpl` | the same, in another proven shape: `judge-panel`, `loop-until-dry`, `self-repair`, `canary`, `tournament`, `map-reduce` | `makeGHM.py flow --pattern <shape>` |
| `brief.md.tmpl` | a ticket of type brief: a whole assignment for another session | `makeGHM.py ticket ... --type brief` |
| `builder.md.tmpl` | `.git/breed/BRIEF.md`: one brief for every builder of a batch of cards | `breedGHM.py batch` |
