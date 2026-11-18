# GithubMaster

Pieces that set up a workspace for Claude sessions, and the bench that proves they stack.

| Folder | Holds |
|---|---|
| `loadout/` | everything applied to a project, by kind (below) |
| `workshop/` | what serves GithubMaster itself: `bench/` (proof and cost of every stack), `maps/` (every piece on one generated page), `vaults/` (the pieces as a picture; what was kept from sources), `archived/` |
| `config/` | GithubMaster's own check list and allowed twins. Max's; sessions cannot edit them |
| `.githooks/`, `.claude/settings.json` | GithubMaster guarding itself (last section) |

A file whose name ends in `GHM` is a tool of GithubMaster itself, so it is never mistaken for a tool of the
same name from somewhere else (Claude Code has its own `doctor`):

| Tool | What it does |
|---|---|
| `loadout/stacks/applyGHM.py` | the way in: run alone it is the guide. Installs a stack in a workspace, or brings one up to date |
| `loadout/stacks/doctorGHM.py` | says whether a workspace's pieces are present, current and running |
| `loadout/stacks/renameGHM.py` | changes a name in every place that knows it; shows every place first |
| `workshop/bench/benchGHM.py` | proves every pair of pieces and every stack, and measures what a stack costs |
| `workshop/bench/checkupGHM.py` | 23 checks on GithubMaster's own parts and whole; the doctor runs them here |
| `workshop/vaults/sources/distillGHM.py` | distills a transcript or article into a short note |

## The kinds in `loadout/`

A piece is `loadout/<kind>/<thing>/<thing>.<variant>/`, installed with `python <piece>/install.py <repo>`.
Each file's docstring is its documentation; there is no second page per piece.
Every piece, what it is and what it needs first: `workshop/maps/PIECES.md`, written by the bench.

| Kind | What it does |
|---|---|
| `starts/` | makes a new workspace |
| `guards/` | refuses an action before it happens |
| `checks/` | gives a verdict before a session ends |
| `kits/` | adds a tool |
| `stacks/` | names a list of pieces; `applyGHM.py <repo> <stack>` installs one and records it in the workspace |
| `practices/` | Max's own words on ways of working no hook can enforce |

Checks are one protected list per workspace, `config/checks.txt`: one command per line, each must exit 0.
Only an installer adds a line. `gate.base --commits` makes git run the same list before every commit.
A check that fails as a session ends sends it back, up to 8 times in one turn. If it still fails, the
response is shut down there and Max is shown why.

## Installing

    python loadout/stacks/applyGHM.py                          # the guide: every start and stack, and what to type
    python loadout/stacks/applyGHM.py <repo> <stack> --plan    # each piece it would install and what it is; installs nothing
    python loadout/stacks/applyGHM.py <repo> <stack>           # prints the same plan, then installs it
    python loadout/stacks/applyGHM.py <repo>                   # the update. Nothing recorded yet: the guide, and at a terminal its questions

A stack is a starting point, not a limit. `--without <piece>` leaves a piece out and `--with "<piece> <arguments>"`
adds one or gives one arguments; a piece is named by its path or its last part (`rtk.base`). Both are written
in the workspace's own `config/stack.txt`, so the update repeats them and no stack file here changes for one
workspace. Under a piece, the plan names what that piece refuses to go without when nothing above it installs it.

    python loadout/stacks/applyGHM.py --owner <name>           # once per PC: what its owner is called

Hooks say that name to a session ("Tell <name>"), and the notes, templates and dashboards a piece writes carry
it; with none set they say "the owner". The name is one line in the home folder, never committed here, and each
workspace takes it the next time a stack is applied to it (`settings_merge.owner`).

A workspace is brought up to date with `python loadout/stacks/applyGHM.py <repo>`: the stacks it recorded
are applied again, with its own choices. A hook is replaced where it stands, never doubled (`settings_merge.merge`). An
installer also adds any hook of its piece the workspace lacked, so a workspace wired by hand with only
some of them has no stack and gets the new file copied in instead.

## No second copy, no rebuild

| Piece | When | Stops |
|---|---|---|
| `starts/*` | making a workspace | a workspace that is a version of the folder beside it (`autotrade.2` beside `Autotrade`) |
| `guards/dupes/dupes.graph` | before a write | a versioned or reordered file, folder, function or class; a specific name that exists elsewhere. Names the existing files a new file shares words with |
| `checks/dupes/dupes.clones` | session end, commit | a twin that arrived by any other route; a copied function body |
| `checks/rebuild/rebuild.island` | session end, commit | a block of new code that uses nothing the repo had and that nothing uses |
| `checks/rebuild/rebuild.judge` | session end, commit | a new file that does an existing file's job under new names. One small-model call, only when there is new code. In no start: install it where rebuilds hurt |

| `kits/graphify/graphify.base+repos` | session start, before a new file | building what another repo already has: the repos in `config/repos.txt` are kept as one graph, and a name another repo defines is pointed at |

A deliberate twin or second build is Max's decision: one line in the workspace's `config/twins-allowed.txt`,
or for a whole workspace in `C:/Program Files/ClaudeCode/sacred/rebuilds-allowed.txt`.
Not caught without the judge: a rewrite under new names that imports even one thing from the old code.

## Kept on by hooks, not by anyone's memory

A tool that somebody has to remember to run is a tool that is off. Each kit keeps itself on at session start:

| Kit | What its hook does without being asked |
|---|---|
| `graphify.base` | rebuilds the graph when a commit or a changed code file is newer than it; lets deleted and archived code leave it; puts graphify's git hooks back if git stopped running them |
| `rtk.base` | says RTK is on and what it saved, or that it is off and why; puts its own missing hook back |
| `skills.base` | names the library skills listed in `config/skills.txt` |

Every hook an installer writes is allowed 1800 seconds, three times Claude Code's own limit (`settings_merge.LIMIT`).

## The doctor

Installed is not the same as working. `loadout/stacks/doctorGHM.py` says which it is, and changes nothing:

    python loadout/stacks/doctorGHM.py <repo> [<repo> ...]   # each piece: present, current, running? One line per fault
    python loadout/stacks/doctorGHM.py --ties                # what GithubMaster needs outside its own folder, and whether it is there

`checks/doctor/doctor.base` runs it at every session start of a workspace, silent unless there is a fault.
A fault is told once: to the first session that starts or resumes after it appears, with the order to tell
the owner. The next sessions get one line that says faults are known and how to list them, a resumed
session nothing, and a fault still there a day later is told again, once.
GithubMaster is not independent of the PC it is on: `--ties` reads the code and lists every program it runs
and every outside path it names. A workspace it set up keeps working without it; only updating one, and
the doctor itself, need GithubMaster.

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

## Proof

    python workshop/bench/benchGHM.py              # every pair of pieces, the named stacks, every selftest
    python workshop/bench/benchGHM.py --stacks     # the named stacks and what they cost (fast)
    python workshop/bench/benchGHM.py --incidents  # every real mistake in `incidents.txt`, typed into a real session
    python workshop/bench/benchGHM.py --worktree   # every hook asked the same things in a checkout and in a worktree of it

Results: `workshop/bench/STACKS.md` and `INCIDENTS.md`, generated, never edited. A new mistake is one new
line in `workshop/bench/incidents.txt`; it stays OPEN there until a guard answers it the way Max wants.

## GithubMaster guards itself

Two layout guards here were once copies of each other, because nothing here ran on GithubMaster. Now:

- the dupes guard runs on every edit made in this repo (`.claude/settings.json`);
- `config/checks.txt` runs when a session ends and before every commit: nothing exists twice (`--all`),
  no island of new code, every selftest passes;
- a variant holds only what differs. Shared code lives once, in the kind's folder or in `settings.base`.

Once per clone, by Max: `git config core.hooksPath .githooks`
