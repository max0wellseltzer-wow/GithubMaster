# loadout/skills/

Skills: one folder per skill, each with one `SKILL.md`. Sorted by theme, then by skill, then by form:

```
loadout/skills/<theme>/<skill>/<skill>.<form>/SKILL.md
```

On this branch only the reading theme's card skills are here, the ones that use the fractal recall cards
(`loadout/kits/find/fractal/fractal.base/fractal.py`):

| Skill | What it does |
|---|---|
| `reading/card-locate/card-locate.find` | find where something is with one `fractal.py find` call |
| `reading/card-locate/card-locate.walk` | walk the cards from the root card down, one `open` per step |
| `reading/fractal-recall/fractal-recall.build` | build a repo's cards from its `graphify-out/graph.json` |
| `reading/fractal-recall/fractal-recall.hook` | add the SessionStart hook that shows the root card |

The whole skills tree, and its installer, is on branch `claude/relaxed-edison-coz07q`.
`{{GHM}}` in a SKILL.md stands for the path of this GithubMaster checkout. Put the path in by hand when you run
a step.
