# GithubMaster

Pieces that set up a workspace for Claude sessions, and the bench that proves they stack.
A workspace is a folder Claude sessions work in. A piece adds one thing to it: a guard, a check or a tool.

## Install on any computer

One line installs `ghm`, GithubMaster's one command, with what it needs (git, uv, python). Safe to run again.

| Computer | Paste this into a terminal |
|---|---|
| macOS, Linux, WSL, a cloud container | `curl -fsSL https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.sh \| sh` |
| Windows (PowerShell) | `irm https://raw.githubusercontent.com/max0wellseltzer-wow/GithubMaster/master/install/install.ps1 \| iex` |
| a Claude Code cloud environment | the setup-script line in `install/README.md` |
| Claude Code (the plugin) | `/plugin marketplace add max0wellseltzer-wow/GithubMaster`, then `/plugin install githubmaster@githubmaster` |

Then open a new terminal and run `ghm init`: it asks which folder, what kind, what it is for and which stack.

| You want | Run |
|---|---|
| a folder set up, one question at a time | `ghm init` |
| whether a workspace's pieces work | `ghm doctor <folder>` |
| a stack on a workspace, or its update | `ghm apply <folder> [<stack>]` |
| the programs the pieces run, installed | `ghm ready <folder> --install-tools` |
| what sessions spent | `ghm usage <folder>` |
| GithubMaster and every workspace made current | `ghm update` |
| GithubMaster out of a workspace (shows what first) | `ghm uninstall <folder>` |
| the dashboard in a browser or on a phone | `ghm serve` (`--lan` for a phone) |
| "Make GHM workspace" on a folder's right-click menu | `ghm shell-integration install` |

Every `ghm` command and what it does: `loadout/ghmGHM.py`. The apps (desktop, phone dashboard, VS Code,
Claude Code plugin): `apps/README.md`. The commands below run the same tools from a clone of this folder.

## Do this first

Every command is run from this folder.

| You want | Run |
|---|---|
| a throwaway try: a folder and one file, no rules | `python loadout/starts/prototype/prototype.base/prototype.py <folder> --purpose "<one sentence>"` |
| a small workspace that needs nothing afterwards | `python loadout/starts/seed/seed.base/seed.py <folder> --purpose "<one sentence>"` |
| a project with its docs, tests and data folders laid out | `python loadout/starts/project/project.base/new_project.py <folder> --purpose "<one sentence>"` |
| more pieces on a workspace that exists | `python loadout/applyGHM.py <repo> <stack>` |
| to know whether a workspace's pieces work | `python loadout/doctorGHM.py <repo>` |
| to know what else ails a workspace (blocked flow, dependencies, eyesight, slow hooks, recurring errors, the last session's death, sleeping worktrees, context breathing) | the clinic, below: `python loadout/<clinician>GHM.py <repo>` |
| the programs a workspace's pieces run (rtk, graphify, Obsidian...) installed | `python loadout/readyGHM.py <repo> --install-tools` |
| a fresh cloud container ready (the environment's setup script runs this) | `python3 -B GithubMaster/loadout/cloudGHM.py .` |

A start needs a folder that is new or empty. No start commits or pushes.

| Stack | Pick it when |
|---|---|
| `lean` | the workspace should waste nothing and risk nothing: what cannot be taken back is denied, command output is shortened, the web plugins are off |
| `lean-cave` | `lean`, and replies should be terse: one short caveman rule by hook (`cave.hook`), never the caveman plugin (ticket 22-cave) |
| `full` | a workspace that has its folders should get every tool: the graph and its map, nothing built twice, memory, the vault with dashboards, short output, fewer plugins, one goal per session, a shutdown stub |
| `knowing` | `seed.base` made the workspace: `full`, plus the deny rules and note templates a seed does not bring |
| `guarded` | a laid-out project needs its layout held, its checks gated, nothing built twice and a session going round in a circle stopped, without the other tools |
| `max` | a laid-out project should get every tool at its fullest: `full`, plus the fractal cards, the vault as a canvas, one graph across repos, memory notes tied to the files they name, the library skills, the doctor, short output and a kept prompt cache |
| `judged` | rebuilds have happened there: `guarded` plus the small-model judge. It spends tokens |
| `project` | never by hand: `project.base` applies it |
| `rhythm` | on top of any stack or preset: one goal per session, a shutdown note, a fresh start when it is cheaper, /clear at a mark |
| `meters` | on top of any: what sessions cost and whether a number is true (bill, meter, cap, counts, cache probe and lint, ledger) |
| `quality` | on top of any: the same failure three times refused, a file edited back and forth refused, a savepoint each prompt, the cheapest falsifying test first |
| `memory-lab` | on top of any: dated memory notes held to a form, loaded in tiers, with as-of answers |
| `toolbox` | on top of any: code that answers what a model would read for (definitions map, changed files, trigram and Bloom indexes, chunk store) |
| `recall` | one session in one repo should find its way by cards, not by reading: `lean`, plus the code graph, the fractal cards over it and long output cut to a pointer |
| `swarm` | a lead in herdr with helpers on subtrees: `recall`, plus the guard that keeps herdr-core inside the rules and the brief that sends a subtree out and folds its answer back |
| `talk` | one long talk, many questions in one session: `lean`, plus the caveman plugin on in the repo |
| `handoff` | on top of any: long work carried by a note the session writes (idle 50 minutes, or near the size it would compact at) and /clear, in place of compaction |
| `compaction` | on top of any: long work carried by automatic compaction near 257,600 tokens and while idle, with the summary told what to keep. The other way to `handoff`: pick one |
| `long` | for the bench: `lean-long`'s pieces (graphify.nomcp aside) with `cache.handoff` added, so the handoff rhythm can be an arm beside the preset |
| `readers` | on top of any: subagents told the card index once, and the two small helper types (lean-reader, lean-worker) that return a card |
| `toolcut` | on top of any: the tools a coding repo never calls denied, with tool search on (solo-recall's cut; `lean-long` cuts with tools.lean instead) |
| `savers` | on top of any, no graph or herdr needed: long output cut to a pointer, a repeated output cut to one line, a warning before a warm cache is thrown away |
| `languages` | on top of any: Max's eight saving languages as skills of the repo (`workshop/vaults/languages/VAULT.md` says which is for what) |
| `safe` | on top of any: secrets, huge files, a push to main and env dumps refused; conflict markers and an unbacked "tests pass" sent back; an undo ring for every edit |
| `plain` | on top of any: plain words (numbered steps, coined words explained, a slower answer when stuck), at start what arrived, where work stopped, what failed last, and `/learn`: hints one rung at a time when the owner wants to understand, not be handed the answer |
| `top5` | on top of any: Max's top 5 savers (unused tool schemas denied, a cache-breaking start hook named, a predicted output said in two words, tests and a syntax check after each edit, what searches did not find). Opt-in |
| `orbit` | on top of any: pieces built beside 7 others (hook errors hookkit swallowed named at start, a session that keeps apologizing sent back, a claimed file that does not exist sent back, the way back said after a command that throws work away, why some lines exist; a question left unanswered sent back, 5 silent minutes broken, a slow command sent to the background, `__pycache__` swept, a plugin's rebuild named) |

Each stack is a list of pieces in `loadout/stacks/<stack>.txt`.

Every usage, memory and quality technique past sessions found, what it measured and the command that installs
it: `workshop/vaults/wayfinder/first-whole-preset/23-every-saver-saved.md`.

## What is where

| Folder | Holds |
|---|---|
| `loadout/` | everything applied to a workspace, by kind (below). At its root: the tools that work on a workspace, `settings_merge.py`, the one library every installer imports, and `README.md`, the programs the pieces run and how each is installed |
| `workshop/` | what serves GithubMaster itself: `build/` (START HERE to make a new piece, stack, preset, map or whole workflow: `makeGHM.py`, templates, 16 recipes; and multi-agent workflow scripts: `opsGHM.py` compiles them from tested operators, `flowGHM.py` checks them, `recipes/design-a-workflow.md`), `bench/` (proof and cost of every stack), `maps/` (every piece on one generated page), `vaults/` (the pieces as a picture; what was kept from sources; handoffs that must outlive a session; `upkeep/`, the commands to remember when updating GithubMaster; `wayfinder/`, maps being charted toward a preset; `languages/`, Max's saving languages, one page each, and which to use when), `archived/` (old versions kept whole: `repo-kit-v2/`, `repo-kit-v3/`, and `brain/`, a copy of `C:/brain` taken 2026-11-28; the live brain is still `C:/brain`) |
| `cloud-environment/` | versioned copies of what lives outside git: the Claude cloud environments and the scheduled tasks. `record.py` adds a version only when something changed; old ones are never edited |
| `install/` | the one-line installers for every system and the cloud setup script |
| `apps/` | GithubMaster outside a terminal: desktop app, phone dashboard, VS Code extension, Claude Code plugins (ghm, caveman) |
| `.github/workflows/` | CI on Windows, macOS and Linux, and the release that builds every download |
| `config/` | GithubMaster's own check list, allowed twins and `renames.txt` (the names freeze: a tracked file under loadout/, workshop/, .claude/ moves only if listed there). Max's; sessions cannot edit them |
| `shared/` | what cloud sessions keep for each other: `skill-maestro/ledger.jsonl`, the skill-maestro ledger in a cloud session (`.claude/skills/skill-maestro/SHARING.md` says why) |
| `.githooks/`, `.claude/settings.json` | GithubMaster guarding itself (last section) |
| `scratch/` | saved long tool output (`scratch/out/`, written by `trim_pointer.py`) and scratch notes; untracked (in `.git/info/exclude`), safe to delete |
| `graphify-out/` | the code graph, rebuilt by `graph_fresh.py` (`graphify update . --force` by hand); untracked (`.gitignore`), safe to delete and rebuild |
| `.claude/workflows/` | saved Workflow-tool scripts. `githubmaster` designs new workflows from a ramble (plan first, then written, linted, dry-run and stranger-tested); `ramble-forge` turns a ramble into one piece; `branch-sieve` (githubmaster's first design) reviews a branch against the house rules before a PR. The Workflow tool is denied in this repo since 2026-12-04 (it was 44,473 bytes of every cloud session's start), so none of these runs until `python loadout/kits/limit/tools/tools.lean/install.py . --keep Workflow` is run and a new session is started; taking its line out of `config/tools-kept.txt` and running the piece again cuts it back |
| `LICENSE` | MIT, copyright THESLOPCompiler. The repository stays private until Max makes it public; the license applies from then |
| `.claude-plugin/` | the manifests that make this repo a Claude Code plugin marketplace (`ghm-lean`, `ghm-guard`, `ghm-find`, `ghm-guide`). Written by `loadout/plugins/pluginGHM.py build`; never edited by hand |

A handoff note that must outlive its session goes in the `perm handoffs` vault under `workshop/vaults/`, named as its `VAULT.md`
says; a file left in Windows Temp can be deleted by disk cleanup. It is GithubMaster's one handoff folder:
`cache.handoff` writes there, and `packet.state` names the newest dated note at session start.
Max's rulings on how to work here are in `loadout/practices/README.md`.

A file whose name ends in `GHM` is a tool of GithubMaster itself, so it is never mistaken for a tool of the
same name from somewhere else (Claude Code has its own `doctor`):

| Tool | What it does |
|---|---|
| `loadout/ghmGHM.py` | `ghm`, the one command: a door into every tool below, the same on every system; also the dashboard server and JSON API the apps use |
| `loadout/applyGHM.py` | the way in: run alone it is the guide. Installs a stack in a workspace, or brings one up to date |
| `loadout/doctorGHM.py` | says whether a workspace's pieces are present, current and running |
| `loadout/acupuncturistGHM.py` | the clinic: where work and usage flow is blocked (git midway, unpushed commits, a swollen start load, scratch), one needle each |
| `loadout/pharmacistGHM.py` | the clinic: Python imports no manifest declares, declared packages nothing imports, pins vs installed |
| `loadout/optometristGHM.py` | the clinic: files Read and Grep see badly (too tall, too wide, minified, generated, binary, mixed line endings) |
| `loadout/physiotherapistGHM.py` | the clinic: times each hook on a probe event; per-tool-call hooks that are stiff, slow or crash |
| `loadout/allergistGHM.py` | the clinic: the same tool error recurring across sessions, what it cost, and the kind of fix |
| `loadout/coronerGHM.py` | the clinic: why the last session here died (cut mid-action, a limit, failing calls, a question left open, edits left uncommitted) |
| `loadout/somnologistGHM.py` | the clinic: worktrees asleep for days, ghosts, merged or gone branches, leftover copies |
| `loadout/pulmonologistGHM.py` | the clinic: peak context and compactions per session, the biggest single tool results, the ones swallowed again and again |
| `loadout/skillsGHM.py` | the skill catalogue: `list`, `check` (every SKILL.md valid) and `install <repo> <name or theme>` into `<repo>/.claude/skills/` |
| `loadout/readyGHM.py` | says whether the programs a workspace's pieces run are on this PC, warns in a banner when not, installs them |
| `loadout/cloudGHM.py` | a cloud container's setup, kept in git (the environment's setup script is one line that runs it) |
| `loadout/renameGHM.py` | changes a name in every place that knows it; shows every place first |
| `loadout/mergeGHM.py` | says what merging two repos would take, before anything is moved; changes nothing |
| `loadout/blessGHM.py` | GithubMaster's blessings: the proven defaults it keeps for its own sessions, each with its receipt; HELD or MISSING, `--apply` fixes what it can |
| `loadout/pushcheckGHM.py` | refuses a push that carries an email address retired from the history (run by `.githooks/pre-push`, on the pushed commits only) |
| `loadout/usageGHM.py` | what a workspace's sessions spent, read from Claude Code's transcripts: tokens, what a session cost at its start and at its largest, cold resumes, goals, stubs, helpers, and a scoreboard; `--anatomy` says where one session's context came from (which tools, which hooks, what a restart delivered again). On command; writes nothing |
| `loadout/scoreGHM.py` | the scoreboard week by week, from usageGHM's counts: % of sessions with one goal, with a shutdown stub, whose last reply said what is left; cold resumes; the newest week against the last week before it that had sessions. On command; writes nothing |
| `workshop/bench/benchGHM.py` | proves every pair of pieces and every stack, and measures what a stack costs |
| `workshop/bench/armsGHM.py` | ranks bench arms by cost, from `usage.txt`: an arm wins only if every one of its runs was right; reads only |
| `workshop/bench/evolveGHM.py` | the loop that improves a piece: write a bet (what failed, why, the fix, which questions it fixes and risks) before the edit; the next bench run settles it as EFFECTIVE, PARTLY, MIXED, HARMFUL or NO EFFECT and says keep or roll back. Bets in `workshop/bench/changes.txt` |
| `workshop/bench/seriesGHM.py` | runs an exam series (N runs per arm) that survives restarts: each launch counts the finished runs in exams.txt and runs the arm with the fewest; relaunch it after a container restart. `--grade` grades the series by code and says VERDICT or NO VERDICT YET |
| `workshop/bench/checkupGHM.py` | 34 checks on GithubMaster's own parts and whole; the doctor runs them here |
| `workshop/vaults/sources/distillGHM.py` | distills a transcript or article into a short note |
| `loadout/mirrorGHM.py` | applyGHM turned around: `unapply` a piece (plan first, `--yes` to do it), `adopt` a hand-wired workspace, `diff` two, `explain` its hooks in plain words, `badge`, a preset's `card`, check a new piece's `name`, `catalog` every piece as JSON |

## The law and the next run

`CONSTITUTION.md` writes down what GithubMaster holds true, 17 articles, each with the file and name in the code that
holds it. The checkup's `constitution` check reads it: a holder renamed or deleted, an article with none, or a false tally is a
fault. `workshop/bench/nextGHM.py` reads usage.txt and says which bench run to buy next: per exam sheet, the leader,
how sure, the risk of stopping now, which verdicts rest on pieces changed since, and the runs worth most per dollar.
`workshop/bench/trimGHM.py <repo>` is the trim loop: it measures what a session carries at start, tries each trim (skills and tools no transcript called, the description cap) with `--settings`, keeps only savings above the noise, and logs every DEAD trim to `trims.txt` so it is never paid for twice. `--apply` writes the kept ones to `settings.local.json`; `--ledger` shows what was tried.

## The kinds in `loadout/`

A piece is `loadout/<kind>/<thing>/<thing>.<variant>/` (a kit: `loadout/kits/<group>/<thing>/...`), installed with `python <piece>/install.py <repo>`.
A start is the one exception: it has no `install.py`, and is run by its own script on a new folder (first table).
Each file's docstring is its documentation; there is no second page per piece.
Every piece, what it is and what it needs first: `workshop/maps/PIECES.md`, written by the bench.

| Kind | What it does |
|---|---|
| `starts/` | makes a new workspace |
| `guards/` | refuses an action before it happens |
| `checks/` | gives a verdict before a session ends |
| `kits/` | adds a tool |
| `stacks/` | names a list of pieces; `applyGHM.py <repo> <stack>` installs one and records it in the workspace |
| `presets/` | a whole way of working in one `<preset>.json`: its pieces, limits and steps, fixed together. `presets/presetGHM.py list` shows them; `apply <preset> <repo>` installs one or changes nothing. `use/` holds the ways of working, `experiments/` the bench arms. Measured picks (2026-11-24 contest, each preset's own line says its result): a person in the session `lean-long`; many questions in one session `lean-talk`; a run nobody pauses in (bench, loop, scheduled) `lean-short`; the next table says which preset fits which situation |
| `practices/` | Max's own words on ways of working no hook can enforce |
| `skills/` | the skill catalogue: `skills/<theme>/<idea>/<idea>.<variant>/SKILL.md`, listed in no session until `skillsGHM.py install <repo> <names>` copies it; `skills/README.md` has the themes |
| `plugins/` | pieces as a Claude Code plugin: hooks that run in any repo with no install step. `plugins/pluginGHM.py build` writes each plugin from its `pieces.txt`; `export <plugin> <folder>` makes the standalone copy for the public directory |

### The kit groups

A kit sits one folder deeper, in its group: `loadout/kits/<group>/<thing>/<thing>.<variant>/`.
A piece is found by its name alone (`rtk.base`), so a stack or workspace that recorded the old path
(the same path without its group folder) still works.

| Group | What it does | Kits |
|---|---|---|
| `kits/find/` | read less to find things | fractal, graphify, index, reads, recall, route, gravity, orphans, entropy, words, recent, firstlook, coupling |
| `kits/shrink/` | shorter output and replies | rtk, trim, caveman, ansi, trace, json, briefs |
| `kits/remember/` | state across clears and sessions | memory, packet, savepoint, compact, shutdown, obsidian, templates, capsule, prompts, decide, recipe, tombstone, undo, rescue |
| `kits/limit/` | what a session may spend or use | budget, cache, deny, goal, plugins, tools, skills, subagents, run, dry, wip, scope, timebox, breath, slow |
| `kits/test/` | tests, bug hunting, run records | tests, lift, bisect, ledger, stop, mutate, twice, golden, chaos |
| `kits/watch/` | the repo across time: what arrived, hotspots, age, rhythm, reverts, the week, the owner's mood, the session's own mood, hook errors swallowed, minutes of silence | watch |
| `kits/guide/` | plain words for the owner: steps, coined words, why a file exists, why some lines exist | guide |
| `kits/mirror/` | this workspace's rules shown to agents that are not Claude | mirror |

Most small kits share `loadout/kits/hookkit.py` (read the event, find the checkout, answer); `settings_merge.kit()` installs one.

### Which preset for which situation

A saving is not universal: what pays on a long session can cost more on a two-prompt one.
`loadout/presets/use/` holds these; `loadout/presets/experiments/<family>/` holds bench arms (race, cross, heir, syn, x, x22, lean-max,
t20, t22, helpers, rhythm), each testing one idea against a `use/` preset. A preset is named by its file name alone, in any folder.

| Situation | Preset | Why (its own `for`) |
|---|---|---|
| one session, one repo, everyday work | `solo-recall` | cheapest whole setup: cards before files, filtered output, capped reads |
| long, context-heavy work; time cheap, usage not | `lean-long` | solo-recall plus tests cut to their evidence, /clear resumes from a packet |
| long, context-heavy work where answers must be right (the default; this repo runs it) | `sure-quality` | lean-long plus five quality lines from Max's languages (quote or say NOT IN CONTEXT; proof words; checkable claims). Headroom sheet, haiku: 12/12 right, $0.0239 median against lean-long's $0.0254 (a tie on cost); 2026-11-29 |
| long work nobody pauses (bench, scheduled jobs) | `lean-short` | lean-long with a 5-minute cache: -52% against bare, -16% against lean-long (wide task, sonnet, 3 runs each, 9/9 right; 2026-11-28) |
| long work, fewer turns (Skeleton output style), subagents kept | `lean-skeleton` | lean-long plus skills.skeleton: against today's lean-long, haiku recall -52% (15 runs), sonnet edit -56% (4 runs); 2026-11-28 |
| long work, fewer turns, no subagents | `lean-bone` | lean-skeleton with tools.core --no-agents: haiku recall -56%, sonnet edit -62%; 2026-11-28 |
| long work using Max's saving languages | `lean-lang` | lean-long plus sutra, longrun, ops-lean, indra as repo skills |
| long work, trying read and memory savers under test | `lean-deep` | kept only if its arms beat lean-long |
| a question over a big corpus of notes, no edits | `deep-read` | breadth over cards, depth by a helper |
| work across several folders | `lean-long` | -29% against bare on the four-folder wide task, 3/3 right; `lead-helpers` measured -1% there (ticket 24) |
| code that must land clean | `ship-guarded` | every guard and the gate |

A preset moves into `use/` only once a bench row shows it pays in its situation; add its row here.

Archived 2026-11-29 (`loadout/presets/archive/`, still applied by name): `lean-talk` (lean-long + caveman@githubmaster:
+22% cost, fewer must-say facts, `workshop/research/2026-11-29_reply-styles/`) and `ultra-cloud` (lost to bare on its one
exam, scored by cost per right answer).

Checks are one protected list per workspace, `config/checks.txt`: one command per line, each must exit 0.
Only an installer adds a line. `gate.base --commits` makes git run the same list before every commit.
A check that fails as a session ends sends it back, up to 8 times in one turn. If it still fails, the
response is shut down there and Max is shown why.

## Installing

Four plugins carry pieces as hooks into any repo (no fixed context cost: a hook adds text only when it has something to say). Each piece is in one plugin only, so any mix
installs without a hook running twice. From this private repo, add the marketplace once, then install any of them:

    /plugin marketplace add max0wellseltzer-wow/GithubMaster
    /plugin install ghm-lean@githubmaster   # savers and the orbit checks
    /plugin install ghm-guard@githubmaster  # guards, limits, the way back
    /plugin install ghm-find@githubmaster   # no reread or search paid twice
    /plugin install ghm-guide@githubmaster  # goal, time box, picked up where left

A repo that has a piece installed runs its own copy; the plugin's hook for it stands aside.

    python loadout/applyGHM.py                          # the guide: every start and stack, and what to type
    python loadout/applyGHM.py <repo> <stack> --plan    # each piece it would install and what it is; installs nothing
    python loadout/applyGHM.py <repo> <stack>           # prints the same plan, then installs it
    python loadout/applyGHM.py <repo>                   # the update. Nothing recorded yet: the guide, and at a terminal its questions
    python loadout/applyGHM.py <repo> <stack> --install-tools   # first installs the programs its pieces run

A piece is files and hooks; the programs it runs (rtk, graphify, uv, Obsidian, claude, hc) are not shipped here.
`loadout/README.md` is the one table of them: which pieces need each, and the command that installs it.
Before the first piece of a stack or preset, `loadout/readyGHM.py` looks for each. One that is missing is shown in a
banner that moves at the terminal: what it stops and the command that installs it. The workspace gets readyGHM's
SessionStart hook: every session start shows the same banner until all is ready, and nothing once it is.

A stack is a starting point, not a limit. `--without <piece>` leaves a piece out and `--with "<piece> <arguments>"`
adds one or gives one arguments; a piece is named by its path or its last part (`rtk.base`). Both are written
in the workspace's own `config/stack.txt`, so the update repeats them and no stack file here changes for one
workspace. Under a piece, the plan names what that piece refuses to go without when nothing above it installs it.

    python loadout/applyGHM.py --owner <name>           # once per PC: what its owner is called

Hooks say that name to a session ("Tell <name>"), and the notes, templates and dashboards a piece writes carry
it; with none set they say "the owner". The name is one line in the home folder, never committed here, and each
workspace takes it the next time a stack is applied to it (`settings_merge.owner`).

A workspace is brought up to date with `python loadout/applyGHM.py <repo>`: the stacks it recorded
are applied again, with its own choices. A hook is replaced where it stands, never doubled (`settings_merge.merge`). An
installer also adds any hook of its piece the workspace lacked, so a workspace wired by hand with only
some of them has no stack and gets the new file copied in instead.

## Words

Every word this repo coined, in one place. The seven kinds are in the table above.

| Word | Means |
|---|---|
| workspace | a folder Claude sessions work in, usually a git repo |
| piece | one thing that can be put on a workspace: the folder `loadout/<kind>/<thing>/<thing>.<variant>/` |
| stackable | anything a stack can name: a piece with an installer, or text that installs nothing, such as a user rule, a practice or a prompt |
| stack | a workflow pieced together from stackables the user picks by need; a stack file in `loadout/stacks/` is one named list |
| preset | a whole way of working: its pieces, limits and steps fixed and measured together. A stackable may be added on top unless it changes what the preset fixes; where a user or a session goes against the preset, the preset wins |
| variant | the word after the dot: one way of doing the thing. `base` is the plain one, `base+map` is base plus a map |
| loadout | everything that can be put on a workspace |
| workshop | what serves GithubMaster itself and goes on no workspace |
| bench | installs every pair of pieces and every stack in throwaway folders, to prove they stack and measure the cost |
| gate | the hook that runs a workspace's check list, `config/checks.txt` |
| twin | a second copy of a file, folder, function or class, under the same name or a versioned one (`thing.2`) |
| rebuild | new code that does again a job existing code does |
| island | a block of new code that uses nothing the repo had and that nothing uses: the mark of a rebuild |
| judge | the one model call in the loadout: a small model says whether a new file redoes an existing file's job |
| kit | a piece that adds a tool: `loadout/kits/<group>/<thing>/` |
| start | a piece that makes a new workspace; it has no `install.py` and runs on a new folder |
| guard | a piece that refuses an action before it happens |
| check | a piece that gives a verdict before a session ends |
| practice | Max's own words on a way of working that no hook can enforce, in `loadout/practices/` |
| doctor | says whether a workspace's pieces are present, current and running |
| checkup | the doctor's extra checks on GithubMaster itself |
| clinic | the doctor's seven colleagues and the acupuncturist: each examines one other body of a workspace, reads only, and names one needle (a command) per finding |
| ties | what GithubMaster needs outside its own folder: programs and paths |
| GHM | ends the name of a tool that belongs to GithubMaster itself |

## No second copy, no rebuild

| Piece | When | Stops |
|---|---|---|
| `starts/*` | making a workspace | a workspace that is a version of the folder beside it (`autotrade.2` beside `Autotrade`) |
| `guards/dupes/dupes.graph` | before a write | a versioned or reordered file, folder, function or class; a specific name that exists elsewhere. Names the existing files a new file shares words with |
| `checks/dupes/dupes.clones` | session end, commit | a twin that arrived by any other route; a copied function body |
| `checks/rebuild/rebuild.island` | session end, commit | a block of new code that uses nothing the repo had and that nothing uses |
| `checks/rebuild/rebuild.judge` | session end, commit | a new file that does an existing file's job under new names. One small-model call, only when there is new code. In no start: install it where rebuilds hurt |
| `kits/find/graphify/graphify.base+repos` | session start, before a new file | building what another repo already has: the repos in `config/repos.txt` are kept as one graph, and a name another repo defines is pointed at |

A deliberate twin or second build is Max's decision: one line in the workspace's `config/twins-allowed.txt`,
or for a whole workspace in `C:/Program Files/ClaudeCode/sacred/rebuilds-allowed.txt`. That second file is not
there until Max creates it for a first rebuild; while it is missing, every start refuses one.
Not caught without the judge: a rewrite under new names that imports even one thing from the old code.

## A program that runs commands for a session

herdr-core's `hc` runs any command in a terminal of its own. No deny or ask rule matches a command that
starts with `hc`, and no write guard sees what it writes: on 2026-11-18 `hc exec git commit` committed in a
workspace that asks before every commit, and `hc keys` reached a helper's permission prompt.
`guards/herdr/herdr.verbs` lets a session look, start a Claude helper at the root of its own workspace or
of one of its worktrees, and drive the helpers it started. Everything else through `hc` is refused, and so
is a command that names `hc` anywhere but in a search or a message; Max is shown the refusal.
Not caught: a variable or alias that holds the name, a copy of the program under another name, a script
file that calls `hc`, the API pipe itself.

## Kept on by hooks, not by anyone's memory

A tool that somebody has to remember to run is a tool that is off. Each kit keeps itself on at session start:

| Kit | What its hook does without being asked |
|---|---|
| `graphify.base` | rebuilds the graph when a commit or a changed code file is newer than it; lets deleted and archived code leave it; puts graphify's git hooks back if git stopped running them |
| `rtk.base` | says RTK is on and what it saved, or that it is off and why; puts its own missing hook back |
| `skills.base` | names the library skills listed in `config/skills.txt` |
| `memory.graph` | ties every live memory note to the files it names: a path-scoped rule per file, loaded only when a session touches it, and the notes as nodes in the code graph (`graphify explain <file>` lists them) |
| every stack and preset | `readyGHM.py --start`: a banner to the owner while a program a piece runs is missing |

Every hook an installer writes is allowed 1800 seconds, three times Claude Code's own limit (`settings_merge.LIMIT`).

## Walls in time, not only in space

The guards above decide where files go and what may run. Two kits give a session edges in time, after Cal
Newport's Deep Work (one task per block, a shutdown ritual) and what models measurably do with crowded context
(`workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md`). Neither calls a model or refuses anything.

| Kit | What it does |
|---|---|
| `goal.line` | a message starting `goal: <one line> \| done: <command>` fences the session: said back once, said again after a compaction, kept by the summary. A second goal in one session is named as one |
| `shutdown.stub` | at session end and at `/clear`, writes facts to resume from (goal, commits, uncommitted files, the last reply's OPEN lines) into the checkout's git folder; the next fresh session is shown it once |
| `shutdown.stub+ask` | the same, and at Stop sends a session back once when it leaves files uncommitted and its last reply has no RESULT / FILES / OPEN / Next line, so the stub carries the session's own words on what is left |

`goal.line` and `shutdown.stub` are in `full` (so in `knowing`) and in `rhythm`: Max's ruling, 2026-11-20, said again 2026-11-27.
The report's five session types are presets in `loadout/presets/experiments/rhythm/`: `plan`, `deep`, `batch`, `review`, `away`.
All five fix the same pieces (the `rhythm` stack's, `shutdown.stub+ask` for `shutdown.stub`, plus deny, trim and the cache warning)
and differ only in their steps and limits, so `presetGHM.py apply <type> .` switches type and leaves nothing behind
(`presetGHM --selftest` holds them to that). Their limits are starting values, not measured: they move to `use/` after a bench row.
`briefs.base` (report rank 7) gives start text one owner: it folds every SessionStart hook into a `briefs.json` in the workspace's `.claude/`
and runs them from one hook, stable text first, under one byte budget, and on a resume shows only the parts that
changed. On a `full` workspace (2026-11-30): a fresh start the same (7.0 KB, under the 9 KB budget); a resume
2,623 B before, 752 B after, 0 B when nothing changed. It is the one installer that takes other pieces' hooks out of
settings.json, so `install.py <repo> --undo` puts them all back; put it last in a stack. In no stack yet. Numbers come before any rule built on them: `loadout/usageGHM.py` and `benchGHM.py --meter` measure; the owner sets the lines.

## The doctor

Installed is not the same as working. `loadout/doctorGHM.py` says which it is, and changes nothing:

    python loadout/doctorGHM.py <repo> [<repo> ...]   # each piece: present, current, running? One line per fault
    python loadout/doctorGHM.py --ties                # what GithubMaster needs outside its own folder, and whether it is there

`checks/doctor/doctor.base` runs it at every session start of a workspace, silent unless there is a fault.
A fault is told once: to the first session that starts or resumes after it appears, with the order to tell
the owner. The next sessions get one line that says faults are known and how to list them, a resumed
session nothing, and a fault still there a day later is told again, once.
At start it also mends two safe things: an untracked hook copy older than GithubMaster's is put back, and a
hook `settings.local.json` runs twice (`.claude/settings.json` runs it too) is taken out (old file kept as `.bak`).
GithubMaster is not independent of the PC it is on: `--ties` reads the code and lists every program it runs
and every outside path it names. A workspace it set up keeps working without it; only updating one, and
the doctor itself, need GithubMaster.

## The clinic

The doctor asks one question: are the pieces working? Eight colleagues ask the others. Each reads only, prints
nothing when all is well, writes each finding as `<point>  <what>  needle: <the smallest command that fixes it>`,
and has a `--selftest`. Those marked start have a piece in `loadout/checks/<name>/<name>.base` that runs them at
every session start (`--start`), where a finding is told once a day.

| Clinician | Examines | When |
|---|---|---|
| acupuncturist | flow: a stale index.lock, git midway, a detached HEAD, commits on no remote, stashes, untracked bulk, CLAUDE.md and rules over budget, a start load that swelled, scratch | start |
| coroner | the last session here: cut mid-action, a usage limit, failing calls, a question left unanswered, edits left uncommitted | start |
| somnologist | sleep: worktrees idle for days, ghost worktrees, merged or gone branches, leftover copies under .claude/worktrees | start |
| pharmacist | prescriptions: undeclared imports, unused dependencies, missing packages, pins that differ from what is installed | start (slow on big repos: on demand here) |
| optometrist | eyesight: what Read and Grep see badly | on demand |
| physiotherapist | mobility: how long each hook takes on a probe event | on demand |
| allergist | allergies: the same error in three or more sessions, or five times in one | on demand |
| pulmonologist | breathing: peak context, compactions, gulps over 40 KB, the same gulp in three sessions | on demand |

    python loadout/<clinician>GHM.py <repo>      # e.g. python loadout/coronerGHM.py .
    python loadout/<clinician>GHM.py --selftest

## Two sessions on one project

Two sessions writing in one folder overwrite each other. Give each its own git worktree: a second
folder on its own branch that shares the repo's history. `claude -w <name>` in the repo starts a
session in a new one; the desktop app does the same when a session is started in a worktree. Merge
the branch when the work is done.

Claude Code runs a worktree's session with the main checkout's hooks and names the worktree only in
what it hands a hook (`cwd`). So every hook that judges or reads the workspace turns to the checkout
that holds the file, or the session's folder: the worktree's own files are what is guarded, checked,
mapped and summed up, each worktree keeps its own guard state, and no session is sent back for what
another left in the main checkout. `benchGHM.py --worktree` asks every hook the same things in a
checkout and in a worktree of it and fails when one answers differently; the checkup names a hook file
that never turns. A hook that serves the repository and not one checkout is listed with its reason in
`workshop/bench/checkupGHM.py` (`PROJECT`).

The doctor says so at session start: a new session in a folder that already holds uncommitted work is told
the work may be another session's, and to start in a worktree instead. It is told, not stopped.

GithubMaster holds itself to this without a lock, because a lock goes stale: its layout guard refuses a
session's edit to any file git tracks in the main folder, and answers with the commands for a worktree.

## Proof

    python workshop/bench/benchGHM.py              # every pair of pieces, the named stacks, every selftest
    python workshop/bench/benchGHM.py --stacks     # the named stacks and what they cost (fast)
    python workshop/bench/benchGHM.py --incidents  # every real mistake in `incidents.txt`, typed into a real session
    python workshop/bench/benchGHM.py --worktree   # every hook asked the same things in a checkout and in a worktree of it
    python workshop/bench/benchGHM.py --exam <repo> --questions <file>   # fresh sessions answer questions about the
                                                   # repo's memory; its own code grades them; a line in exams.txt
    python workshop/bench/benchGHM.py --exam <repo> --questions <file> --arm bare --arm <preset>
                                                   # the usage harness: the same questions with no preset and with
                                                   # each preset, hooks on; every measure per question in usage.txt
                                                   # `--arm <preset>~<piece>`: the preset without that piece
    python workshop/bench/benchGHM.py --rent       # what each piece bought: its leave-one-out arms against the preset
    python workshop/bench/benchGHM.py --odds       # how likely each saving in usage.txt is to be chance: all the questions a
                                                   # piece was tried on together, by exact relabelling. No session, no tokens
    python workshop/bench/benchGHM.py --startload <repo>   # what a session there carries before anyone types, by part
    python workshop/bench/benchGHM.py --hindsight [N]  # every tool call in this PC's transcripts (the newest N) asked again
                                                   # of the hooks that can answer it: what each would have replaced,
                                                   # kept out of the context and refused. No session, no tokens
    python workshop/bench/benchGHM.py --meter <repo>   # each hook a real workspace has, timed on its own; prints only

Results: `workshop/bench/STACKS.md` and `INCIDENTS.md`, generated, never edited. A new mistake is one new
line in `workshop/bench/incidents.txt`; it stays OPEN there until a guard answers it the way Max wants.

## GithubMaster guards itself

Two layout guards here were once copies of each other, because nothing here ran on GithubMaster. Now:

- the dupes guard runs on every edit made in this repo (`.claude/settings.json`);
- `config/checks.txt` runs when a session ends and before every commit: nothing exists twice (`--all`),
  no island of new code, every selftest passes;
- a variant holds only what differs. Shared code lives once, in the kind's folder or in `loadout/settings_merge.py`;
- the checkup reports a fault while the repo has no remote: until then every commit exists only on this disk.

Once per clone, by Max: `git config core.hooksPath .githooks`
