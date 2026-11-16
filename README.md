# GithubMaster

Pieces that set up a workspace for Claude sessions, and the bench that proves they stack.

| Folder | Holds |
|---|---|
| `loadout/` | everything applied to a project, by kind (below) |
| `workshop/` | what serves GithubMaster itself: `bench/` (proof and cost of every stack), `archived/` |
| `config/` | GithubMaster's own check list and allowed twins. Max's; sessions cannot edit them |
| `.githooks/`, `.claude/settings.json` | GithubMaster guarding itself (last section) |

## The kinds in `loadout/`

A piece is `loadout/<kind>/<thing>/<thing>.<variant>/`, installed with `python <piece>/install.py <repo>`.
Each file's docstring is its documentation; there is no second page per piece.

| Kind | What it does | Pieces |
|---|---|---|
| `starts/` | makes a new workspace | `seed.base` (one file, needs nothing after), `project.base` (skeleton plus the pieces it lists) |
| `guards/` | refuses an action before it happens | `layout` (one guard, two layouts: seed's, and `layout.repokit`), `rules.base`, `dupes.graph` |
| `checks/` | gives a verdict before a session ends | `gate.base` (runs the list), `sweep.repokit`, `dupes.clones`, `rebuild.island`, `rebuild.judge` |
| `kits/` | adds a tool | `settings.base` (shared by every installer), `deny`, `templates`, `obsidian`, `graphify`, `memory`, `rtk`, `plugins` |
| `stacks/` | names a list of pieces and applies it | `guarded`, `judged`, `project`; `apply.py <repo> <stack>` installs one and records it in the workspace |
| `practices/` | Max's own words on ways of working no hook can enforce | `README.md` |

Checks are one protected list per workspace, `config/checks.txt`: one command per line, each must exit 0.
Only an installer adds a line. `gate.base --commits` makes git run the same list before every commit.
A check that fails as a session ends sends it back, up to 8 times in one turn. If it still fails, the
response is shut down there and Max is shown why.

A workspace is brought up to date with `python loadout/stacks/apply.py <repo>`: the stacks it recorded
are applied again. A hook is replaced where it stands, never doubled (`settings_merge.merge`). An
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

A deliberate twin or second build is Max's decision: one line in the workspace's `config/twins-allowed.txt`,
or for a whole workspace in `C:/Program Files/ClaudeCode/sacred/rebuilds-allowed.txt`.
Not caught without the judge: a rewrite under new names that imports even one thing from the old code.

## Two sessions on one project

Two sessions writing in one folder overwrite each other. Give each its own git worktree: a second
folder on its own branch that shares the repo's history. `claude -w <name>` in the repo starts a
session in a new one; the desktop app does the same when a session is started in a worktree. Every
piece here works in a worktree, and each worktree keeps its own guard state. Merge the branch when
the work is done.

## Proof

    python workshop/bench/bench.py              # every pair of pieces, the named stacks, every selftest
    python workshop/bench/bench.py --stacks     # the named stacks and what they cost (fast)

Results: `workshop/bench/STACKS.md`, generated, never edited.

## GithubMaster guards itself

Two layout guards here were once copies of each other, because nothing here ran on GithubMaster. Now:

- the dupes guard runs on every edit made in this repo (`.claude/settings.json`);
- `config/checks.txt` runs when a session ends and before every commit: nothing exists twice (`--all`),
  no island of new code, every selftest passes;
- a variant holds only what differs. Shared code lives once, in the kind's folder or in `settings.base`.

Once per clone, by Max: `git config core.hooksPath .githooks`
