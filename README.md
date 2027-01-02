# GithubMaster

Pieces that set up a workspace for Claude sessions, and the bench that proves they stack.
A workspace is a folder Claude sessions work in. A piece adds one thing to it: a guard, a check or a tool.

Slim version (make and apply workflows, presets, stacks; no bench, no checks): the repo max0wellseltzer-wow/githubmaster-pocket.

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
| to say it in your own words: the command or the piece for it, nothing run | `ghm "it keeps forgetting what we decided"` |
| how this folder stands, and the one command to run next | `ghm` (a program: `ghm api here`) |
| a folder set up with no question asked | `ghm go [<folder>]` |
| what the doctor found, repaired | `ghm fix [<folder>]` |
| a folder set up, one question at a time | `ghm init` |
| the brief to fill in before each task (short prompts cost the most in the 2026-10-31 usage atlas) | `ghm brief` |
| whether a workspace's pieces work | `ghm doctor <folder>` |
| a stack on a workspace, or its update | `ghm apply <folder> [<stack>]` |
| the programs the pieces run, installed | `ghm ready <folder> --install-tools` |
| what sessions spent | `ghm usage <folder>` |
| GithubMaster and every workspace made current | `ghm update` |
| GithubMaster out of a workspace (shows what first) | `ghm uninstall <folder>` |
| the dashboard in a browser or on a phone | `ghm serve` (`--lan` for a phone) |
| buttons instead of commands: press one and its steps run in order | `ghm serve`, then the Buttons page; in a terminal `ghm chain list` and `ghm chain run <name> <folder>` |
| every clinician on a workspace in one go | `ghm clinic <folder>` |
| a button made from one plain sentence | `ghm compile "Friday check: check health, then what did I spend" --save` |
| a button run at every session start in a workspace | `ghm chain on <name> <folder>` (`off` stops it, and takes the start hook out with the last one) |
| a button run on every workspace this PC tracks | `ghm chain run <name> --all` |
| a button as one sentence, to copy to another PC | `ghm chain show <name>`, then there `ghm compile "<that sentence>" --save` |
| a whole GHM process from one press: ship, sweep, piece, pulls, current and ten more | `ghm press` lists them, `ghm press <name>` runs one; `/press <name>` in a Claude session, cloud or PC |
| one screen for a session that knows nothing about a repo: the next move, what it forgot, the repo as a star map | `ghm cockpit`, and `ghm cockpit fly <the work in plain words>` for where it lies; `ghm serve` draws it on the Cockpit page |
| the same press, done by your other machine | `ghm press <name> --on pc` (or `--on cloud`), then `/press inbox` in a session there |
| a prompt to stay in: buttons by number, plain phrases, every command | `ghm console <folder>` |
| a cloud agent that opens one proven GHM fix a run as a draft PR (a Claude API key, from a clone) | `ghm nightshift setup`, then `ghm nightshift run` (`schedule on` for daily) |
| "Make GHM workspace" on a folder's right-click menu | `ghm shell-integration install` |

Every `ghm` command, what goes in and what comes out: `CONTRACT.md` (proven by `workshop/bench/surfaceGHM.py`). The code: `loadout/ghmGHM.py`. The apps (desktop, phone dashboard, VS Code,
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
| to know what else ails a workspace (blocked flow, dependencies, eyesight, slow hooks, recurring errors, the last session's death, sleeping worktrees, context breathing) | all at once: `ghm clinic <repo>`; one at a time, the clinic, below: `python loadout/<clinician>GHM.py <repo>` |
| the programs a workspace's pieces run (rtk, graphify, Obsidian...) installed | `python loadout/readyGHM.py <repo> --install-tools` |
| a fresh cloud container ready (the environment's setup script runs this) | `python3 -B <GithubMaster>/loadout/cloudGHM.py .` |

A start needs a folder that is new or empty. No start commits or pushes.

| Stack | Pick it when |
|---|---|
| `frugal` | the stack `ghm init` recommends (not the default: the default is the preset `keel`, Max, 2026-12-18; `frugal` is also a preset, below): few pieces, each aimed at a measured cost. The graph asked first from the shell, memory notes and an Obsidian vault so nothing is explained twice, one goal per session, a resume note, unused plugins and tools off. Text is added to a prompt only when it sets a goal; nothing sends a session back |
| `lean` | the workspace should waste nothing and risk nothing: what cannot be taken back is denied, command output is shortened, the web plugins are off |
| `full` | a workspace that has its folders should get every tool: the graph and its map, nothing built twice, memory, the vault with dashboards, short output, fewer plugins, one goal per session, a shutdown stub |
| `knowing` | `seed.base` made the workspace: `full`, plus the deny rules and note templates a seed does not bring |
| `guarded` | a laid-out project needs its layout held, its checks gated, nothing built twice and a session going round in a circle stopped, without the other tools |
| `max` | a laid-out project should get every tool at its fullest: `full`, plus the fractal cards, the vault as a canvas, one graph across repos, memory notes tied to the files they name, the library skills, the doctor, short output and a kept prompt cache |
| `judged` | rebuilds have happened there: `guarded` plus a reviewer, once before a pull request merges: does it redo something, could it be simpler. It spends tokens |
| `project` | never by hand: `project.base` applies it |
| `rhythm` | on top of any stack or preset: one goal per session, a shutdown note, a fresh start when it is cheaper, /clear at a mark |
| `cpu` | on top of any, in every workspace of a PC that runs several sessions at once: files, git, cores, memory and whatever the workspace's `<repo>/config/cpu.txt` names take turns, between sessions and between the helpers of one, and `ghm cpu` shows, steers and grades them |
| `meters` | on top of any: what sessions cost and whether a number is true (bill, meter, cap, counts, cache probe and lint, ledger) |
| `quality` | on top of any: the same failure three times refused, a file edited back and forth refused, a savepoint each prompt, the cheapest falsifying test first |
| `memory-lab` | on top of any: dated memory notes held to a form, loaded in tiers, with as-of answers |
| `toolbox` | on top of any: code that answers what a model would read for (definitions map, changed files, trigram and Bloom indexes, chunk store) |
| `systems` | on top of any: routines sessions did by hand, done by code with a small model only at the judgment points (ship cycle, an already-done preflight; more in waves) |
| `safe` | on top of any: secrets, huge files, a push to main and env dumps refused; conflict markers and an unbacked "tests pass" sent back; an undo ring for every edit |
| `chorus` | on top of any: Haiku helps by itself: where you left off (with a haiku of it), the piece for a trouble you describe, your correction as a rule, fresh eyes on a command that keeps failing, the asks a reply left out; in the background, `ghm haiku try` proves it on your computer, `ghm haiku off` stops it |
| `plain` | on top of any: plain words (numbered steps, coined words explained, a slower answer when stuck), at start what arrived, where work stopped, what failed last, and `/learn`: hints one rung at a time when the owner wants to understand, not be handed the answer |
| `emote` | on top of any: replies as a fixed emote legend where words were only narration (an Emote style: the Max rules plus the caveman.emote legend); facts, errors and steps stay words. Measured a LOSS (+15 to +21%, 2026-12-18): try only |
| `foolproof` | on top of any, for an owner who says yes without reading: `safe` + `quality`, a bare yes narrowed to the last undoable step, every plan must carry `Verify:` and `Undo:` lines, every question's first option the recommended safe one, and a big cut or weaker test let through only by a typed `cut: ok`, never a click |
| `top5` | on top of any: Max's top 5 savers (unused tool schemas denied, a cache-breaking start hook named, a predicted output said in two words, tests and a syntax check after each edit, what searches did not find). Opt-in |
| `spark` | on top of any, for long sessions whose rules must hold to the end: braces that pin the rules word for word, write a red check before each edit and sweep every earlier part when a rule changes; the goal, rulings and files read kept through compaction. Not measured yet (`SPARK.md` in `loadout/presets/experiments/drafts/`) |
| `orbit` | on top of any: pieces built beside 7 others (hook errors hookkit swallowed named at start, a session that keeps apologizing sent back, a claimed file that does not exist sent back, the way back said after a command that throws work away, why some lines exist; a question left unanswered sent back, 5 silent minutes broken, a slow command sent to the background, `__pycache__` swept, a plugin's rebuild named) |
| `recall` | one session in one repo that should find its way by cards, not by reading: `lean`, plus the code graph, the fractal cards over it, a folder's card when a file there is first touched, long output cut to a pointer, and a warning before a warm prompt cache is thrown away |
| `swarm` | a lead in herdr with helpers on subtrees: `recall`, plus the guard that keeps hc inside the rules, and the brief that sends one subtree out to a helper and folds its answer back into one card |
| `talk` | long talks (many questions in one session): `lean`, plus `caveman.core --style tight` (reply rules once at session start). Measured 2026-12-18 on spark-long: 30% fewer reply words with facts and how-to steps kept, 5% cheaper over ten questions (a tie), 18% over 30 turns, ties on build work; the caveman plugin it replaced measured a loss |
| `deck` | many Claude sessions at once, desktop and cloud, run by Max's Deck program (repo deck): one session holds the slot to write; bloated sessions are reborn from their card. Install Deck first; no saving measured as a stack yet |
| `handoff` | on top of any: long work carried across a lost cache, a full context and a new session in place of automatic compaction (a state packet at every reply's end, a handoff written before the prompt cache is lost) |
| `languages` | on top of any: Max's eight saving languages as repo skills (sutra, sutra-glyph, longrun, ops-lean, indra, indra-corpus, braid, receipt-cage); `workshop/vaults/languages/VAULT.md` says which is for what |
| `savers` | on top of any: the savers that need no graph and no herdr (long output cut to a pointer, a repeated output cut to one line, a warm-cache warning, runaway paid `claude -p` calls refused) |
| `flow` | on top of any: big asks worked in focused bursts. A big prompt is first split into 3-7 one-subject blocks in .flow/plan.md (nothing else is written until the plan is whole); the `bursts` flow then gives each block a dream, one helper started clean with only its brief, and a blind judge |
| `spendwatch` | on top of any: what this session is spending while it spends it (its tokens in the status line, the folders that cost most, a price that says when to start fresh, a stop at a limit you set) |
| `night` | on top of any: jobs of yours that run after a session ends, with no model, each under a time limit; `sleep_cards.py` prints the questions asked most |
| `repeats` | on top of any but `trims`: a test run that prints nearly what it did before costs a line, and one line when a session makes the same call again and again |
| `finish` | on top of any: what must hold before "done" (the check list, which stops asking when nothing changed; the one test command; no TODO left in the changed lines) |
| `desk` | on top of any: small commands for when a question comes up (which passages are nearest, what did a run give, which start text does nobody use). Nothing runs until asked |
| `situations` | on top of any: 430 to 720 bytes of standing orders for the kind of job a prompt is, once each, none when unsure. Whether they help is not measured |
| `moments` | on top of any (the default `keel` has it): 127 useful pieces nobody turned on, asleep. 81 wake by themselves at their moment, 46 when you ask ("which files keep changing?", or `ghm do "..."`); 0 bytes at start. `ghm moments` lists them, `ghm moments off <piece>` silences one |

Each stack is a list of pieces in `loadout/stacks/<stack>.txt`.

Every usage, memory and quality technique past sessions found, what it measured and the command that installs
it: `workshop/vaults/wayfinder/first-whole-preset/23-every-saver-saved.md`.

## What is where

| Folder | Holds |
|---|---|
| `loadout/` | everything applied to a workspace, by kind (below). At its root: the tools that work on a workspace, `settings_merge.py`, the one library every installer imports, and `README.md`, the programs the pieces run and how each is installed |
| `workshop/` | what serves GithubMaster itself: `build/` (START HERE to make a new piece, stack, preset, map or whole workflow: `makeGHM.py`, templates, 21 recipes; and multi-agent workflow scripts: `opsGHM.py` compiles them from tested operators, `flowGHM.py` checks them, `workshop/build/recipes/design-a-workflow.md`), `bench/` (proof and cost of every stack), `maps/` (every piece on one generated page, and `ASKED.md`: what Max asked for, in his words, and what answers it), `vaults/` (the pieces as a picture; what was kept from sources; handoffs that must outlive a session; `upkeep/`, the commands to remember when updating GithubMaster; `wayfinder/`, maps being charted toward a preset; `languages/`, Max's saving languages, one page each, and which to use when), old versions (repo-kit v2 and v3, a 2026-11-28 copy of `C:/brain`) are no longer on master: they are kept whole on the branch `archive/workshop-archived` (`git fetch origin archive/workshop-archived`, then `git show origin/archive/workshop-archived:workshop/archived/<path>`) |
| `cloud-environment/` | versioned copies of what lives outside git: the Claude cloud environments and the scheduled tasks. `record.py` adds a version only when something changed; old ones are never edited |
| `install/` | the one-line installers for every system and the cloud setup script |
| `apps/` | GithubMaster outside a terminal: desktop app, phone dashboard, VS Code extension, Claude Code plugins (ghm, caveman) |
| `.github/workflows/` | CI on Windows, macOS and Linux, and the release that builds every download |
| `config/` | GithubMaster's own check list and allowed twins. Max's; sessions cannot edit them |
| `.githooks/`, `.claude/settings.json` | GithubMaster guarding itself (last section) |
| `.claude/workflows/` | saved Workflow-tool scripts. `githubmaster` designs new workflows from a ramble (plan first, then written, linted, dry-run and stranger-tested); `ramble-forge` turns a ramble into one piece; `branch-sieve` (githubmaster's first design) reviews a branch against the house rules before a PR. The Workflow tool is denied in this repo since 2026-12-04 (it was 44,473 bytes of every cloud session's start), so none of these runs until `python loadout/kits/limit/tools/tools.lean/install.py . --keep Workflow` is run and a new session is started; taking its line out of `config/tools-kept.txt` and running the piece again cuts it back |
| `LICENSE` | MIT, copyright THESLOPCompiler. The repository stays private until Max makes it public; the license applies from then |
| `.claude-plugin/` | the manifests that make this repo a Claude Code plugin marketplace (`ghm-lean`, `ghm-guard`, `ghm-find`, `ghm-guide`). Written by `loadout/plugins/pluginGHM.py build`; never edited by hand |

A handoff is one block the session prints and Max pastes into the next one; it needs no file and no commit (`/handoff`).
A note worth keeping as a record goes in the `perm handoffs` vault under `workshop/vaults/`, named as its `VAULT.md`
says; a file left in Windows Temp can be deleted by disk cleanup. It is GithubMaster's one handoff folder:
`cache.handoff` writes there, and `packet.state` names the newest dated note at session start.
Max's rulings on how to work here are in `loadout/practices/README.md`.

A file whose name ends in `GHM` is a tool of GithubMaster itself, so it is never mistaken for a tool of the
same name from somewhere else (Claude Code has its own `doctor`):

| Tool | What it does |
|---|---|
| `loadout/ghmGHM.py` | `ghm`, the one command: a door into every tool below, the same on every system; also the dashboard server and JSON API the apps use |
| `loadout/cockpitGHM.py` | `ghm cockpit`: the one move, forgotten files, 22 instruments and 12 lenses, from git history alone |
| `loadout/pressGHM.py` | `ghm press`: one door to every button, the baton lines and the chains, on this machine or held by git for the other one |
| `loadout/chainGHM.py` | the buttons: a chain is a named list of ghm commands run in order (`ghm chain`), kept per PC and held to a fence of commands; also `ghm clinic` (every clinician in one go), `ghm compile` (a sentence into a button), `ghm console` (a prompt), and the start hook of `chain.start` |
| `loadout/applyGHM.py` | the way in: run alone it is the guide. Installs a stack in a workspace, or brings one up to date |
| `loadout/doctorGHM.py` | says whether a workspace's pieces are present, current and running |
| `loadout/acupuncturistGHM.py` | the clinic: where work and usage flow is blocked (git midway, unpushed commits, a swollen start load, scratch, and the last session's pulse), one needle each |
| `loadout/pulseGHM.py` | the clinic: the pulse the acupuncturist reads: where the last session spent more than this workspace usually does (`ghm pulse`) |
| `loadout/pharmacistGHM.py` | the clinic: Python imports no manifest declares, declared packages nothing imports, pins vs installed |
| `loadout/optometristGHM.py` | the clinic: files Read and Grep see badly (too tall, too wide, minified, generated, binary, mixed line endings) |
| `loadout/physiotherapistGHM.py` | the clinic: times each hook on a probe event; per-tool-call hooks that are stiff, slow or crash; `--prefix`: start hooks whose bytes change between starts |
| `loadout/allergistGHM.py` | the clinic: the same tool error recurring across sessions, what it cost, and the kind of fix |
| `loadout/coronerGHM.py` | the clinic: why the last session here died (cut mid-action, a limit, failing calls, a question left open, edits left uncommitted) |
| `loadout/somnologistGHM.py` | the clinic: worktrees asleep for days, ghosts, merged or gone branches, leftover copies; `--end` (SessionEnd here) quietly removes a session's own finished worktrees |
| `loadout/audiologistGHM.py` | the clinic: which start and prompt hook messages sessions acted on, and the ones nobody heeds (`--aid`: draft one-line rewrites) |
| `loadout/gastroenterologistGHM.py` | the clinic: files sessions read and never used again, and the sessions that read most for nothing |
| `loadout/orthopedistGHM.py` | the clinic: where in the repo sessions waste tokens (trimmed outputs, errors, re-reads, retries), as a heat map |
| `loadout/neurologistGHM.py` | the clinic: what each compaction summary forgot of the files, scripts and standing asks before it |
| `loadout/hospitalistGHM.py` | the clinic: handoff notes graded by whether the next session used what they named |
| `loadout/nurseGHM.py` | one line of vital signs (commits, start load, hearing, digestion, error share), kept day by day with `--record` |
| `loadout/pulmonologistGHM.py` | the clinic: peak context and compactions per session, the biggest single tool results, the ones swallowed again and again |
| `loadout/skillsGHM.py` | the skill catalogue: `list`, `check` (every SKILL.md valid) and `install <repo> <name or theme>` into `<repo>/.claude/skills/` |
| `loadout/readyGHM.py` | says whether the programs a workspace's pieces run are on this PC, warns in a banner when not, installs them |
| `loadout/cloudGHM.py` | a cloud container's setup, kept in git (the environment's setup script is one line that runs it) |
| `loadout/renameGHM.py` | changes a name in every place that knows it; shows every place first |
| `loadout/mergeGHM.py` | says what merging two repos would take, before anything is moved; changes nothing |
| `loadout/pushcheckGHM.py` | refuses a push that carries an email address retired from the history, or a lossy merge that drops the other side's changes (`--range origin/master..HEAD` by hand; run by `.githooks/pre-push`, on the pushed commits only) |
| `loadout/usageGHM.py` | what a workspace's sessions spent, read from Claude Code's transcripts: tokens, what a session cost at its start and at its largest, cold resumes, goals, stubs, helpers, and a scoreboard; `--anatomy` says where one session's context came from (which tools, which hooks, what a restart delivered again). On command; writes nothing |
| `loadout/scoreGHM.py` | the scoreboard week by week, from usageGHM's counts: % of sessions with one goal, with a shutdown stub, whose last reply said what is left; cold resumes; the newest week against the last week before it that had sessions. On command; writes nothing |
| `loadout/weeklyGHM.py` | one plain-words page for the owner (weekly.md): what landed this week, what waits on him (open pull requests, handoff asks), how sessions go (scoreGHM's own numbers). Works offline: a part it cannot read is named on the page. On command; writes only that page |
| `workshop/bench/benchGHM.py` | proves every pair of pieces and every stack, and measures what a stack costs |
| `workshop/bench/yieldGHM.py` | the multiplier: for a kind of task, the preset and model with the most RIGHT answers per dollar and how many times a bare session (`pick "<task>"`); which workflow phases may run on a cheaper model (`workflows`, `--apply`). Reads usage.txt; writes nothing without `--apply` |
| `workshop/bench/evolveGHM.py` | the loop that improves a piece: write a bet (what failed, why, the fix, which questions it fixes and risks) before the edit; the next bench run settles it as EFFECTIVE, PARTLY, MIXED, HARMFUL or NO EFFECT and says keep or roll back. Bets in `workshop/bench/changes.txt` |
| `workshop/bench/seriesGHM.py` | runs an exam series (N runs per arm) that survives restarts: each launch counts the finished runs in exams.txt and runs the arm with the fewest; relaunch it after a container restart. `--grade` grades the series by code and says VERDICT or NO VERDICT YET |
| `workshop/bench/retireGHM.py` | the pieces the bench's `--rent` calls COSTS, each with the presets and stacks that name it and the lines that would take it out; prints, never edits or runs |
| `workshop/bench/stampGHM.py` | `stamp <preset>` prints the `pieces_sha:` line a research page that prints a verdict carries; `check` says whether each stamp is still CURRENT, and lists verdict pages with none |
| `workshop/bench/heardGHM.py` | whether each correction in `loadout/practices/README.md` reached code: reads its sidecar `holders.txt`, faults a holder that is gone, lists the rows that are words only |
| `workshop/bench/checkupGHM.py` | the checks on GithubMaster's own parts and whole; the doctor runs them here |
| `workshop/vaults/sources/distillGHM.py` | distills a transcript or article into a short note |
| `loadout/mirrorGHM.py` | applyGHM turned around: `unapply` a piece (plan first, `--yes` to do it), `adopt` a hand-wired workspace, `diff` two, `explain` its hooks in plain words, `badge`, a preset's `card`, check a new piece's `name`, `catalog` every piece as JSON |

## The law and the next run

`CONSTITUTION.md` writes down what GithubMaster holds true, 18 articles, each with the file and name in the code that
holds it. The checkup's 30th check reads it: a holder renamed or deleted, an article with none, or a false tally is a
fault. `workshop/bench/nextGHM.py` reads usage.txt and says which bench run to buy next: per exam sheet, the leader,
how sure, the risk of stopping now, which verdicts rest on pieces changed since, and the runs worth most per dollar.
`workshop/bench/trimGHM.py <repo>` is the trim loop: it measures what a session carries at start, tries each trim (skills, tools and project MCP servers no transcript called or typed as `/name`, the description cap) with `--settings`, keeps only savings above the noise, and logs every trim to `trims.txt`, so a DEAD one is never paid for twice. `--apply` writes the kept ones to `settings.local.json`; `--ledger` shows what was tried.

## The kinds in `loadout/`

A piece is `loadout/<kind>/<thing>/<thing>.<variant>/` (a kit: `loadout/kits/<group>/<thing>/...`), installed with `python <piece>/install.py <repo>`.
A start is the one exception: it has no `install.py`, and is run by its own script on a new folder (first table).
Each file's docstring is its documentation; there is no second page per piece.
Every piece, what it is and what it needs first: `workshop/maps/PIECES.md`, written by the bench (`benchGHM.py --map`;
not committed, so parallel branches never conflict on it).
GHM modular, the games and the things that are only fun, each a domain of its own: `workshop/maps/domains/`.

What Max asked for, in his exact words, and which piece answers it: `workshop/maps/ASKED.md`. Search it in his words.

| Kind | What it does |
|---|---|
| `starts/` | makes a new workspace |
| `guards/` | refuses an action before it happens |
| `checks/` | gives a verdict before a session ends |
| `kits/` | adds a tool |
| `stacks/` | names a list of pieces; `applyGHM.py <repo> <stack>` installs one and records it in the workspace |
| `presets/` | a whole way of working in one `<preset>.json`: its pieces, limits and steps, fixed together. `presets/presetGHM.py list` shows them; `apply <preset> <repo>` installs one or changes nothing. `use/` holds the ways of working, `experiments/` the bench arms; the next table says which preset fits which situation |
| `baton/` | not a kind of piece: the lines and stations `ghm baton` walks. A line is a job in a few lines of text; GHM does and proves its steps, git (the branch `baton-held`) or fab0 holds it while it waits for you, a clock or another session (`loadout/batonGHM.py` says why and how) |
| `practices/` | Max's own words on ways of working no hook can enforce |
| `skills/` | the skill catalogue: `skills/<theme>/<idea>/<idea>.<variant>/SKILL.md`, listed in no session until `skillsGHM.py install <repo> <names>` copies it; `skills/README.md` has the themes |
| `plugins/` | pieces as a Claude Code plugin: hooks that run in any repo with no install step. `plugins/pluginGHM.py build` writes each plugin from its `pieces.txt`; `export <plugin> <folder>` makes the standalone copy for the public directory |
| `faculties/` | a lasting power of Claude's, called by name (`faculties/<faculty>/faculty.json`): several flows and hives, its own memory in the project it works on, judged from outside, changed by its scores. Draft; `faculties/README.md` has the five tests and the first, the thinker |
| `hookd/` | not a kind of piece: the warm hook server. A hook command with `sh "$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun" ` in front runs in a forked child of one warm python per session, with the same output and exit code (`hookd.py --selftest`, `bench`). A switchboard slot of PreToolUse, PostToolUse or UserPromptSubmit runs warm with no wrapper written |

### The kit groups

A kit sits one folder deeper, in its group: `loadout/kits/<group>/<thing>/<thing>.<variant>/`.
A piece is found by its name alone (`rtk.base`), so a stack or workspace that recorded the old path
(the same path without its group folder) still works.

| Group | What it does | Kits |
|---|---|---|
| `kits/find/` | read less to find things | fractal, graphify, index, reads, recall, route, gravity, orphans, entropy, words, recent, firstlook, coupling |
| `kits/shrink/` | shorter output and replies | rtk, trim, caveman, ansi, trace, json, briefs, glossary |
| `kits/remember/` | state across clears and sessions | memory, packet, savepoint, compact, shutdown, obsidian, templates, capsule, prompts, decide, recipe, tombstone, undo, rescue, antigram, owner |
| `kits/limit/` | what a session may spend or use | budget, cache, deny, goal, plugins, tools, skills, subagents, switchboard, run, dry, wip, scope, timebox, breath, slow |
| `kits/test/` | tests, bug hunting, run records | tests, lift, bisect, ledger, stop, mutate, twice, golden, chaos, deep |
| `kits/watch/` | the repo across time: what arrived, hotspots, age, rhythm, reverts, the week, the owner's mood, the session's own mood, hook errors swallowed, minutes of silence | watch |
| `kits/guide/` | plain words for the owner: steps, coined words, why a file exists, why some lines exist | guide |
| `kits/mirror/` | this workspace's rules shown to agents that are not Claude | mirror |
| `kits/reflex/` | code answers a prompt in place of the model (0 model tokens); glue is not a reflex | route (reflex, nerve, dispatch) |

Most small kits share `loadout/kits/hookkit.py` (read the event, find the checkout, answer); `settings_merge.kit()` installs one.

### Which preset for which situation

A saving is not universal: what pays on a long session can cost more on a two-prompt one.
`loadout/presets/use/` holds most of these; `loadout/presets/experiments/<family>/` holds bench arms (cross, cs, cx, heir, helpers, lace,
lean-max, lever, race, rhythm, s22, soup, syn, t20, t22, t26, x, x22, z), each testing one idea against a `use/` preset, and
`loadout/presets/experiments/drafts/` holds presets not yet benched. Three rows below live outside `use/`: `keel` in `loadout/presets/experiments/keel/`, `bone-ledger` in `loadout/presets/experiments/layers/`, and `soup-champion`, in
`loadout/presets/experiments/soup/` (names are frozen). A preset is named by its file name alone, in any folder.

| Situation | Preset | Why (its own `for`) |
|---|---|---|
| one session, one repo, everyday work | `solo-recall` | cheapest whole setup: cards before files, filtered output, capped reads |
| long, context-heavy work; time cheap, usage not | `lean-long` | solo-recall plus tests cut to their evidence, /clear resumes from a packet |
| the default 2026-12-10 to 2026-12-12 (since 2026-12-18 it is `keel`), still the conservative pick: `everywhereGHM.py on frugal` | `frugal` | the frugal stack with lean-long's limits (not its git-instructions cut); nothing sends a session back for another reply. A folder on sure-quality is moved to it at its next session start |
| everyday work where the checkers are worth their extra replies (the default 2026-11-29 to 2026-12-10) | `sure-quality` | lean-long plus five quality lines (quote or NOT IN CONTEXT, proof words, checkable claims, was/now/because, never-compress list); since 2026-12-05 the conductor's one savings line |
| long work nobody pauses (bench, scheduled jobs) | `lean-short` | lean-long with a 5-minute cache: -52% against bare, -16% against lean-long (wide task, sonnet, 3 runs each, 9/9 right; 2026-11-28) |
| long work, fewer turns (Skeleton output style), subagents kept | `lean-skeleton` | lean-long plus skills.skeleton: against lean-long, haiku recall -52% (15 runs each), sonnet edit (rent task) -56% (4 runs each), medians; 2026-11-28 (run.py go, `workshop/research/2026-11-25_stack-experiments/results.jsonl`; not in usage.txt) |
| long work, fewer turns, no subagents | `lean-bone` | lean-skeleton with tools.core --no-agents: against lean-long, haiku recall -56% (15 runs each; usage.txt's recall-exam rows that day give -20% against lean-long, 25 runs v 15), sonnet edit (rent task) -62% (4 runs each), medians; 2026-11-28 (run.py go, `workshop/research/2026-11-25_stack-experiments/results.jsonl`; not in usage.txt) |
| long work using Max's saving languages | `lean-lang` | lean-long plus sutra, longrun, ops-lean, indra as repo skills |
| long work, trying read and memory savers under test | `lean-deep` | kept only if its arms beat lean-long |
| a question over a big corpus of notes, no edits | `deep-read` | breadth over cards, depth by a helper |
| work across several folders | `lean-long` | -28% against bare (wide task, sonnet, 4 runs v 3, all right; wide-exam 9447a9c52134, 2026-11-28); `lead-helpers` +0% against bare there (wide task, sonnet; ticket 24) |
| code that must land clean | `ship-guarded` | every guard and the gate |
| the default (Max, 2026-12-18): every folder that has not chosen a preset; a spark-long folder, GithubMaster's own, keeps it | `keel` | a context/data system: the owner's words, edits, checks and obligations kept as data by hooks; a budgeted register at session boundaries, a conflict check on overriding prompts, a Stop gate on open obligations; slim tools, with Workflow and Agent open only while ultra code is on. Three-session exam, 8 paired rounds (haiku): 9,9,9,9,8,9,8,9 at $0.023 against bone-ledger 9,7,7,9,6,9,9,9 at $0.029; GHM proof: `soupGHM.py proven keel`. See `workshop/research/2026-12-18_keel/RESULTS.md` |
| `keel` plus what Max asked for on 2027-01-01, for a PC that chose it: `everywhereGHM.py on keel-harbor` (undo: `on`) | `keel-harbor` | `keel` with the Skeleton output style, its steps shown at every start, 22 skills on a shelf and web search on; not raced against `keel` yet (`workshop/research/2027-01-01_one-preset/`) |
| the default for some hours on 2026-12-18 | `bone-ledger` | lean-bone plus the ledger start layer only, in `loadout/presets/experiments/layers/`. GHM proof: headroom-exam haiku 6/6 RIGHT at 0.53x bare. Three-session exam paired with bone-layers: same checks (7, 9, 7), 0.76x its cost; see `workshop/research/2026-12-17_start-layers/RESULTS.md` |
| bred from bone-ledger, not the default (bench 2026-12-19: PROVEN, 6 runs, 0.414x bare, +11.9 RIGHT points against bone-ledger's +28.6) | `forge-max` | bone-ledger plus compact.indra, memory.recipes, stop.decider, packet.handbrief and the meta piece flow.mod; in `loadout/presets/experiments/drafts/` |
| the default for some hours on 2026-12-18; a repo map and red/green proof on top of the ledger | `bone-layers` | lean-bone plus three start layers (atlas, ledger, proof). Held-out three-session exam (haiku, 3 runs, code-graded): 9/9 every run at 512k tokens a task, bare 9/9 at 1,097k, soup-champion 9/9 at 1,108k, lean-bone 9, 9, 7, x-apex 7, 7, 7. SWE-bench Verified (10 instances, sonnet, 1 run): 3/10 against bare 5/10, inside the pre-registered noise band; GHM bench (`soupGHM.py proven bone-layers`): headroom-exam haiku, 6/6 RIGHT at 0.61x bare; see `workshop/research/2026-12-17_start-layers/RESULTS.md` |
| the default 2026-12-13 to 2026-12-17 | `soup-champion` | bred by `workshop/bench/soupGHM.py` from the bench rows: deny.base, plugins.lean, four working lines (effortLevel low until 2026-12-14). headroom-exam, haiku, 3 rounds: 5/6 RIGHT at $0.153 per RIGHT against bare 5/5 at $0.223 |
| long projects and giant contexts (the default 2026-12-12 only; barely measured) | `spark-long` | frugal's core plus the spark layer and giant-context keepers (compaction near 300k, state packet on /clear); see `loadout/presets/use/spark-long.json`. Bench (`soupGHM.py proven spark-long`): 4 headroom-exam haiku runs on 2026-12-13, 4/4 RIGHT, 0.65x bare's cost a run; soup-champion is 0.47x on the same sheet (7 runs) |

The goal line (more than 50% fewer billed tokens than bare, answers still right, proven 5 v 5) is not met.
The best so far, 5 v 5 on one long task (ticket 43; medians, as above):

| Preset | Against bare, 5 v 5 |
|---|---|
| `lean-bone` | against bare, billed tokens -31%, dollars -29% (long-cloud e421333d6a2b, sonnet, 5 runs each, 5/5 right; 2026-12-04) |
| `lean-skeleton` | against bare, billed tokens -30%, dollars -29% (long-cloud e421333d6a2b, sonnet, 5 runs each, 5/5 right; 2026-12-04) |
| `lean-long` | against bare, billed tokens -20%, dollars -17% (long-cloud e421333d6a2b, sonnet, 5 runs each, 5/5 right; 2026-12-04) |
| `lean-short` | against bare, billed tokens -19%, dollars -29% (long-cloud e421333d6a2b, sonnet, 5 runs each, 4/5 right; 2026-12-04); one answer wrong, so it earns nothing |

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
    /plugin install ghm-find@githubmaster   # no search paid twice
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

Every word this repo coined, in one place. The six kinds are in the table above.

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
| judge | the one model call in the loadout: once before a pull request merges, on the changed lines only: does this redo an existing file's job, could it be simpler |
| doctor | says whether a workspace's pieces are present, current and running |
| checkup | the doctor's extra checks on GithubMaster itself |
| clinic | the doctor's seven colleagues and the acupuncturist: each examines one other body of a workspace, reads only, and names one needle (a command) per finding |
| ties | what GithubMaster needs outside its own folder: programs and paths |
| GHM | ends the name of a tool that belongs to GithubMaster itself |

## Kept on by hooks, not by anyone's memory

A tool that somebody has to remember to run is a tool that is off. Each kit keeps itself on at session start:

| Kit | What its hook does without being asked |
|---|---|
| `graphify.base` | rebuilds the graph when a commit or a changed code file is newer than it; lets deleted and archived code leave it; puts graphify's git hooks back if git stopped running them |
| `rtk.base` | says RTK is on and what it saved, or that it is off and why; puts its own missing hook back |
| `memory.graph` | ties every live memory note to the files it names: a path-scoped rule per file, loaded only when a session touches it, and the notes as nodes in the code graph (`graphify explain <file>` lists them) |
| every stack and preset | `readyGHM.py --start`: a banner to the owner while a program a piece runs is missing |

Every hook an installer writes is allowed 1800 seconds, three times Claude Code's own limit (`settings_merge.LIMIT`),
except a hook on one tool call (PreToolUse, PostToolUse, PostToolUseFailure): 120 seconds (`settings_merge.TOOL`), since those
run in well under a second and a stuck one held the tool call for half an hour. The few that do slow work on purpose
keep 600 (`settings_merge.LONGER`).

## Deeper sections (read only when it is your task)

They live in `workshop/maps/DEEPER.md`:

- No second copy, no rebuild
- A program that runs commands for a session
- Walls in time, not only in space
- The doctor
- The clinic
- Two sessions on one project
- Proof

## GithubMaster guards itself

Two layout guards here were once copies of each other, because nothing here ran on GithubMaster. Now:

- the dupes guard runs on every edit made in this repo (`.claude/settings.json`);
- `config/checks.txt` runs when a session ends and before every commit: nothing exists twice (`--all`),
  no island of new code, every selftest passes;
- a variant holds only what differs. Shared code lives once, in the kind's folder or in `loadout/settings_merge.py`;
- the checkup reports a fault while the repo has no remote: until then every commit exists only on this disk.

Once per clone, by Max: `git config core.hooksPath .githooks`
