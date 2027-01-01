# Build: make new pieces, stacks, presets, maps, whole workflows and workflow scripts

Everything for building something NEW for GithubMaster, in one place: `makeGHM.py`, which makes the files;
`lookGHM.py`, which only reads and says what exists and how it relates; the templates; and the recipes (the ways of
working past sessions used to build GithubMaster itself).
Nothing here is read at session start and nothing is wired to a hook. You come here when you go looking.

Every command is run from the GithubMaster folder.

## Look first (reads only, changes nothing)

| You want to know | Run |
|---|---|
| everything there is, counted, on one screen | `python -B workshop/build/lookGHM.py catalog` |
| what one thing is, where it lives, what uses it, what proves it | `python -B workshop/build/lookGHM.py what <name>` |
| how two presets or stacks differ (pieces, arguments, limits, settings, steps) | `python -B workshop/build/lookGHM.py diff <a> <b>` |
| which pieces nobody can get with one command (in no stack, no preset) | `python -B workshop/build/lookGHM.py unused` |
| make or refresh the slim pocket copy (no bench, ~1k files) | `python -B workshop/build/pocketGHM.py build <new folder>`, then `check <folder>` |
| make a small GithubMaster with only what a preset, stack, piece or workspace needs (kept current by itself) | `ghm lens make <folder> <name>...` |
| whether a map's tickets are well formed | `python -B workshop/build/lookGHM.py map-check [<map>]` |
| which recipe fits | `python -B workshop/build/lookGHM.py recipe "<words>"` |
| the saved workflow scripts (`.claude/workflows/`): name, phases, what for | `python -B workshop/build/flowGHM.py list` (also in `lookGHM.py catalog` and `what <name>`; from anywhere: `ghm run flow list`) |

## Make (writes one new file or folder, never overwrites)

| You want to make | Run | Then |
|---|---|---|
| see everything this can make | `python -B workshop/build/makeGHM.py` | |
| a whole new workflow, idea to preset | `python -B workshop/build/makeGHM.py steps workflow` | follow its 9 steps |
| a piece (a guard, check or kit) | `python -B workshop/build/makeGHM.py piece kits/<group>/<thing>/<thing>.<variant> "<what it does>"` and when it wakes: `--hook <events> --wakes "<moment>"`, `--asked "<words>"` or `--by "<what starts it>"` | the steps it prints |
| a piece that is a hook (on `hookkit.py`) | the same, plus `--hook UserPromptSubmit,SessionStart:startup` | the steps it prints |
| a stack (a list of pieces anyone can add to) | `python -B workshop/build/makeGHM.py stack <name> "<pick it when>"` | the steps it prints |
| a preset (a whole fixed way of working) | `python -B workshop/build/makeGHM.py preset <name> "<for>" [--from <preset>]` | the steps it prints |
| a map (big work as tickets across sessions) | `python -B workshop/build/makeGHM.py map <slug> "<where it ends>"` | the steps it prints |
| a ticket on a map | `python -B workshop/build/makeGHM.py ticket <map> <slug> "<question>" --type <type>` | |
| a brief for another session | `python -B workshop/build/makeGHM.py ticket <map> <slug> "<assignment>" --type brief` | `recipes/brief-another-session.md` |
| to know what to work on next in a map | `python -B workshop/build/makeGHM.py frontier <map>` | |
| to close a ticket | `python -B workshop/build/makeGHM.py close <map> <NN> "<decision>"` | |
| a multi-agent workflow script, DESIGNED for you from a ramble | the Workflow tool: `{name: "githubmaster", args: {ramble: "<idea>"}}`; then again with `go: true` | `recipes/design-a-workflow.md` |
| githubmaster's args with the forge's readings (heat, Max's own words, past lessons) | `python -B workshop/build/flowGHM.py args "<ramble>"` or `args well:<n>` | pass the JSON as the Workflow's args |
| to keep a githubmaster run, so its findings teach the next one | `python -B workshop/build/flowGHM.py record <result.json>` | `forge/forgeGHM.py life`, `lessons` |
| a workflow script by hand (`.claude/workflows/<name>.js`), with its fixture | `python -B workshop/build/makeGHM.py flow <name> "<what it does>" [--pattern judge-panel\|loop-until-dry\|self-repair\|canary\|tournament\|map-reduce]` | fill the TODOs; `makeGHM.py steps flow` |
| to build a workflow from operators, with a 0-token cost table of its variants first | `python -B workshop/build/opsGHM.py explain <spec.json>`, `search <spec.json>`, then `compile <spec.json>` | example spec: `templates/ops-spec.example.json` |
| to see a workflow's whole shape on one screen (phases, agents, the human gate, what it hands back) | `python -B workshop/build/flowGHM.py storyboard <name>` | |
| to check a workflow script before it spends a token (lint + dry run with stub agents) | `python -B workshop/build/flowGHM.py check <name> --args '<json>'` | until FLOW OK |
| many pieces from bred cards: what is left, batches + a builder brief, proof of what builders made | `python -B workshop/build/breedGHM.py todo`, then `batch`, then `check` | `recipes/breed-to-build.md` |
| to check a preset before benching it | `python -B workshop/build/makeGHM.py check-preset <preset>` | |
| to move a measured preset to `use/`, with its README row | `python -B workshop/build/makeGHM.py promote <preset> "<situation>"` | |
| the message that starts a new session on one ticket | `python -B workshop/build/makeGHM.py prompt <map> <NN>` | paste it into a new session |

makeGHM never overwrites a file and refuses a name that is taken. A new piece is made so that it FAILS its own
selftest until every TODO is filled, so the commit gate stops a half-made piece.

## Words (the short version; the full one is README.md, "Words")

| Word | Means | Lives in |
|---|---|---|
| piece (stackable) | one thing added to a workspace: a guard, a check or a tool; anything a stack can name | `loadout/<kind>/.../<thing>.<variant>/install.py` |
| stack | a list of pieces; you may add more on top | `loadout/stacks/<name>.txt` |
| preset | a whole way of working: pieces + limits + steps, measured together; nothing added on top that changes what it fixes | `loadout/presets/use/` (proven) or `experiments/<family>/` (not yet) |
| map | a big question cut into tickets, worked across sessions | `workshop/vaults/wayfinder/<slug>/` |
| bench | the proof: pairs, stacks, and arms measured against bare | `workshop/bench/` |

## Folders here

| Folder / file | Holds |
|---|---|
| `makeGHM.py` | the maker: `piece` (`--hook`), `stack`, `preset` (`--from`), `promote`, `map`, `ticket`, `frontier`, `close`, `prompt`, `check-preset`, `steps` |
| `breedGHM.py` | the breeder's pipeline: `todo`, `batch`, `check`, `crosses` (recipe `breed-to-build.md`) |
| `opsGHM.py` | the workflow compiler: a JSON spec of tested operators (scout, hunt, canary, fan, refute, bracket, dedup, critic, gate, act, report, and the spark blocks ledger, prove, sweep) -> script + fixture that pass `flowGHM.py check`, chaos included; `explain` prints the plan on one screen; `search` dry-runs every variant of the spec's `vary` knobs and prints agents and tokens, cheapest first, for 0 tokens (`--max-tokens`, `--archive`) |
| `flowGHM.py` | the workflow-script checker: `check` (lint, then a 0-token dry run under node with stub agents: agents per phase, schemas, loops, gates, a token range), `list`; githubmaster's door to the forge: `args`, `record` |
| `../../.claude/workflows/` | the saved workflow scripts: `githubmaster` (designs new workflows), `ramble-forge` (a ramble to one piece), `branch-sieve` (a pre-PR review against the house rules), `doc-drift` and `test-gap` (compiled by `opsGHM.py`); `variant-hunt` (where else a found bug lives) and `spec-compliance` (code against the document that specifies it), both changed copies from trailofbits/skills (CC BY-SA 4.0); each `<name>.fixture.json` drives its dry run through every phase |
| `lookGHM.py` | the looker: `catalog`, `what`, `diff`, `unused`, `map-check`, `recipe`. Reads only |
| `releaseGHM.py` | a GitHub release from this machine (GitHub Actions runs nothing): `plan`, then `make vX.Y.Z [--add <desktop installer>]...`: checks, `verifyGHM --full`, builds, tag, draft release by `gh api` |
| `notesGHM.py` | `leave FILE "this confused me"` a note on a file (`workshop/vaults/notes/`); `gather` ranks files by readers confused: doc-fix candidates |
| `templates/ops-spec.{bug-swarm,preset-parliament,preset-crossover,master-apprentice}.json` | specs of four plan-only workflows (ideas 31, 33, 11, 28); compiled in `.claude/workflows/` |
| `templates/` | what makeGHM fills in (its README lists each) |
| `forge/` | an idea's whole life: Max's wishes already said (`well`), a ramble's heat, the ramble-forge workflow's args, and where each forged idea is now (`forge/README.md`) |
| `recipes/` | 21 ways of working, one page each: when, why, steps, a real example (its README is the index) |

## Rules that refuse you if you forget them

- Nothing twice. Search first (`recipes/find-before-build.md`); the dupes guard and the gate refuse copies.
- `config/` is Max's. A session never edits it. A check line is added only by an installer.
- A new kit group or family is Max's decision (eight he agreed to in wayfinder ticket 19: index, recall, route, budget, lab,
  ledger, sleep, lift). makeGHM refuses a new family unless `--new-family` is given, after his yes.
- Generated pages are never edited by hand: `workshop/maps/PIECES.md`, `workshop/bench/STACKS.md`,
  `usage.d/`, `changes.txt`, `exams.d/`. PIECES.md and pieces.canvas are not committed (they conflicted at
  every merge): `benchGHM.py --map` writes them, the checkup does too. The logs are one file per row
  (`workshop/bench/rowsGHM.py`), so branches that both add rows merge with no conflict.
- A preset moves to `use/` only with a bench row that shows it pays; then a row in README.md's preset table.
- Hooks are standard-library Python. A program a piece needs is not shipped; it gets a row in `loadout/README.md`.
- Max's rulings on how to work: `loadout/practices/README.md`. Quote them; never reword them.
- Edits go in a worktree, not the main folder (the guard says how when it refuses).

## Check this folder

    python -B workshop/build/makeGHM.py --selftest
    python -B workshop/build/lookGHM.py --selftest
    python -B workshop/build/flowGHM.py --selftest      (makeGHM's selftest runs it too, so the gate does)
    python -B workshop/build/opsGHM.py --selftest       (likewise)
