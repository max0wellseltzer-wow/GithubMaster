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
| `checks/` | gives a verdict before a session ends | `gate.base` (runs the list), `sweep.repokit`, `dupes.clones`, `rebuild.island` |
| `kits/` | adds a tool | `settings.base` (shared by every installer), `deny`, `templates`, `obsidian`, `graphify`, `memory`, `rtk`, `plugins` |
| `practices/` | agreed ways of working no hook can enforce | `README.md` |

Checks are one protected list per workspace, `config/checks.txt`: one command per line, each must exit 0.
Only an installer adds a line. `gate.base --commits` makes git run the same list before every commit.

An older workspace is brought up to date by running the installer of each piece it has again: a hook
is replaced where it stands, never doubled (`settings_merge.merge`).

## No second copy, no rebuild

| Piece | When | Stops |
|---|---|---|
| `starts/*` | making a workspace | a workspace that is a version of the folder beside it (`autotrade.2` beside `Autotrade`) |
| `guards/dupes/dupes.graph` | before a write | a versioned or reordered file, folder, function or class; a specific name that exists elsewhere. Names the existing files a new file shares words with |
| `checks/dupes/dupes.clones` | session end, commit | a twin that arrived by any other route; a copied function body |
| `checks/rebuild/rebuild.island` | session end, commit | a block of new code that uses nothing the repo had and that nothing uses |

A deliberate twin or second build is Max's decision: one line in the workspace's `config/twins-allowed.txt`,
or for a whole workspace in `C:/Program Files/ClaudeCode/sacred/rebuilds-allowed.txt`.
Not caught, stated: a rewrite under new names that imports even one thing from the old code.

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
