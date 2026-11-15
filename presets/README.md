# presets — what a coding project starts from

| folder | holds |
|---|---|
| `in-use/` | presets we still use. Start every new project from one of these |
| `drafts/` | presets being built or tried, not yet trusted for a real project. Moved to `in-use/` once Max says so |
| `archived/` | outdated presets, kept as history. Never used to start a project |

## In use
| preset | use it when | command |
|---|---|---|
| `in-use/seed/` | a new project in an empty folder, and the repo should depend on nothing afterwards | `python C:/GithubMaster/presets/in-use/seed/seed.py C:/<folder> --purpose "<one sentence>"` |
| `in-use/project-kit/` | a new project in an empty folder: lays out the repo, then runs `repo-kit` | `python C:/GithubMaster/presets/in-use/project-kit/new_project.py C:/<folder> --purpose "<one sentence>"` |
| `in-use/repo-kit/` | a repo already exists and needs the tools (Obsidian, graphify, `.claude/` guards), or re-applying them | `python C:/GithubMaster/presets/in-use/repo-kit/setup_repo.py C:/<repo> --templates <dir> --new-notes <dir> [--check "<cmd>"]` |

A preset starts any new software folder Claude Code builds in, not only a GitHub repo: each runs `git init`
locally, and nothing goes to GitHub unless Max says so.

Each preset's own `README.md` says what it makes. None of them commits, pushes or creates a GitHub repo.
`project-kit` needs `repo-kit` beside it in the same folder; move them together.
