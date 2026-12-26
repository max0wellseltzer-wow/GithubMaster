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
| memory | recall and memory: error fixes, recipes, rejected ideas, memory checks, indra memory, recall probes, distill |
| carry | handoff and continuity: state packet, shutdown stub, session brief, helpers, savepoints, NOTES.md, traps |
| setup | starting a workspace: the wizard, stacks and presets, the three starts, caveman modes, settings and rules you add |
| health | upkeep: doctor, blessings, checkup, selftests, graph freshness, hook twins and timing, stale docs, occupied folders |
| reading | reading less: cards, outlines, cold folders, dead ends, focus packs, expectations |
| cost | tokens, dollars and cache: bills, usage windows, cache advice, token counts, lean headless runs |
| testing | catching breakage: the falsifier, the first bad commit, the tests that matter, the planted bugs, the attacks on a claim |
| bench | the harness's own science: bets settled, arms and receipts, what each piece rents, odds, headroom, model routes |
| discipline | thinking straight and honest: goal anchor, budget quote, one-target cycles, premises, evidence tiers, honest finders, receipts, owner practices, session ends |
| vault | notes and knowledge in an Obsidian vault: owner question queue, provenance headers, stale notes, idea cards, wayfinder tickets, survey tables, exports |
| meta | the skills about skills and notes: output-shape lints, skill and CLAUDE.md size, lead measures, dense tables |
| guards | guards and safety: refusals and checks the owner can trust (deny rules tested, gate set up, tripwires, breakers, loop and package asks, refusal digest, safe renames) |
| flow | flow blocks: Claude's own work as stackable steps (inspire, work, first-hand, save-gate) and flows built from them; `flow.py` runs them |
| fleet | many sessions and PRs at once: PR census, stale-branch update, duplicate PRs, task mining, waves of helpers, integrating branches and their silent collisions, premise checks, union merges of logs, refused actions (flows: `fleet-sweep`, `fleet-wave`) |
| nodupes | no rebuilds, no duplicates: search before writing, twin and stray checks, merge planning, corrections turned into checks, sealed questions |
| borrowed | the best of other people's published skills, read before they were added: least code, doubt, docs first, bug variants, property tests, /goal lines, Tarot for ties, pixel art effects, a clickable diff review. Each folder's `SOURCE.txt` names the author, the exact version, the license and what was changed |

Every idea not built yet, and its theme: `BACKLOG.md`.

## The forge loop (how a new skill is made here)

1. `skill-dupe-check-quick` / `-deep`: does one exist already? EXISTS, EXTEND, WRAP or NEW.
2. `idea-card-write` / `skill-bet-sealed`: the target, fixed before the build.
3. `/skill-creator`: the draft and its tests.
4. `grade-the-grader-static` / `-run`: the tests can tell the skill from no skill.
4b. Run the tests for real, with and without the skill: `python -B workshop/bench/benchGHM.py --skill-evals <theme or
   folder> --model haiku` (Skill tool on in both arms; about half a cent a run). Rows go to `workshop/bench/skillevals.txt`;
   `--skill-evals-report` ranks every skill by its lift and names the ones NEVER CALLED (the description misses its
   asks) and WORSE THAN NONE.
5. `skill-verdict-sign` / `-calibrated`: WIN, LOSS or TIE; TOO FEW under 6 cases (checkup warns on one reported anyway).
6. `skill-cost-listing` / `-full`: what it costs on every request and per use.
7. `skill-rent-report` / `-shelve`: is it used; hide what is not.
8. `skill-incident-log` / `-replay`: every misfire becomes a test; back to step 2.
