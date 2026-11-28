# loadout/skills: GithubMaster's skill catalogue

Skills built from GithubMaster's pieces and ideas. None of them is listed in any session until it is installed,
so the catalogue can be large and still cost nothing. `.claude/skills/` (the skills this repo's own sessions get)
stays small, as its README asks.

## Use it

| You want | Run |
|---|---|
| see every skill, one line each | `python loadout/skillsGHM.py list` |
| see one theme | `python loadout/skillsGHM.py list --theme forge` |
| install skills into a repo | `python loadout/skillsGHM.py install <repo> <name or theme> ...` |
| install everything | `python loadout/skillsGHM.py install <repo> --all` |
| check every SKILL.md is valid | `python loadout/skillsGHM.py check` |

Installed skills land in `<repo>/.claude/skills/<name>/`. `{{GHM}}` in a SKILL.md becomes this repo's path,
so an installed skill can call GithubMaster's tools from anywhere.

## Layout

```
loadout/skills/<theme>/<idea>/<idea>.<variant>/SKILL.md     one skill (name: <idea>-<variant>, or <idea> for .base)
loadout/skills/<theme>/<idea>/<script>.py                   a script shared by the idea's variants
loadout/skills/<theme>/<idea>/<idea>.<variant>/evals/       the skill's tests (skill-creator layout; never installed)
```

One idea can have several versions when that makes sense: e.g. `.quick` and `.deep`, or `.report` (reads
only) and `.shelve` (acts). Each version is a whole skill on its own.

## Themes

| Theme | For |
|---|---|
| forge | making skills: check for duplicates, bet on a target, test the tests, judge, cost, rent, incidents |
| testing | catching breakage: the falsifier, the first bad commit, the tests that matter, the planted bugs, the attacks on a claim |
| bench | the harness's own science: bets settled, arms and receipts, what each piece rents, odds, headroom, model routes |

Every idea not built yet, and its theme: `BACKLOG.md`.

## The forge loop (how a new skill is made here)

1. `skill-dupe-check-quick` / `-deep`: does one exist already? EXISTS, EXTEND, WRAP or NEW.
2. `skill-bet-card` / `-sealed`: the target, fixed before the build.
3. `/skill-creator`: the draft and its tests.
4. `grade-the-grader-static` / `-run`: the tests can tell the skill from no skill.
5. `skill-verdict-sign` / `-calibrated`: WIN, LOSS or TIE.
6. `skill-cost-listing` / `-full`: what it costs on every request and per use.
7. `skill-rent-report` / `-shelve`: is it used; hide what is not.
8. `skill-incident-log` / `-replay`: every misfire becomes a test; back to step 2.
