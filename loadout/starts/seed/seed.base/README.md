# seed — start a repo that needs nothing afterwards

**Use this** for a new coding project in an empty folder. One command, and the
repo refers to no preset again.

```
python C:/GithubMaster/loadout/starts/seed/seed.base/seed.py C:/<folder> --purpose "<one sentence: what it is>"
python C:/GithubMaster/loadout/starts/seed/seed.base/seed.py C:/<folder> --update      # refresh the guard only
python C:/GithubMaster/loadout/starts/seed/seed.base/seed.py --selftest                # prove it, in a temp folder
```
Options: `--name <pkg>` (package name; default the folder's), `--remote <url>` (sets origin,
never pushes). It refuses a folder that is not empty, runs `git init`, then runs the repo's
own `tools/check.py` so you see it working before you trust it. It never commits, pushes,
creates a GitHub repo, installs anything or touches the network.

## How it differs from `project.base`
| | `starts/project/project.base` | `starts/seed/seed.base` |
|---|---|---|
| files in the preset | a script, a skeleton, plus the pieces of the `project` stack | one file, plus `guards/rules/rules.base/rule_guard.py` copied in |
| `CLAUDE.md` in a new repo | none; only Max writes one (`rule_guard.py`) | none; same `rule_guard.py` |
| what a seeded repo needs later | the preset, to re-apply or update hooks | nothing |
| absolute paths outside the repo | graphify's interpreter in `.mcp.json` | none |
| Obsidian / graphify / MCP | wired in | not wired; apply the `knowing` stack if wanted |
| proof it works | run it and look | `--selftest`: 18 behaviours, in a temp folder |

The point of one file: there is no skeleton directory to drift out of step with the script
that copies it, and no way to half-install. The point of a repo that needs nothing: a repo
cannot be broken by a preset it does not depend on.

## What the new repo refuses
`.claude/guard.py` is the whole protection, in the repo, standard library only. It denies a
path listed in `config/do-not-edit.txt`; a new file outside the layout, whether through the
editing tools or a shell redirect, `tee`, `touch`, `cp`, `mv`, `mkdir` or a download; and
any edit that grows what the next session reads at startup past its budget. Then it sweeps
at the end and will not let a session finish while a stray file exists, whatever route it
arrived by — which is the half that holds, since no interception catches every way of
writing a file.

Heredoc bodies are stripped and the command is tokenised shell-aware before the check
looks, so a commit message that mentions `cp` or `mv` is not read as a command. A guard
that fires on a commit message teaches a session to work around it.

## Two limits, stated rather than hidden
`python script.py` can write anything and is allowed, because forbidding it would forbid
the work. The sweep catches the file afterwards, which is why detection exists.

A relative path in a shell command is judged against the repo root, not the shell's
working directory, which the hook cannot see. So a command run from elsewhere with a
relative target may be refused even when it was harmless. It errs toward refusing; pass an
absolute path.
