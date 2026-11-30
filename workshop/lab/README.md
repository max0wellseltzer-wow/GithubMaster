# lab: test anything

The bench (`workshop/bench/`) proves GithubMaster's own pieces. The lab tests anything: a repo, a folder, a
Claude Code workspace, and whatever subject a new plug-in adds. Each line of a trial file is done to a
throwaway copy, and the lab writes a generated report next to the trial file (`<name>.md`, never edited by hand).

```
python workshop/lab/labGHM.py workshop/lab/trials/markupsafe.txt
python workshop/lab/labGHM.py --list
```

The run exits 1 if any line is open, so CI or a hook can use it as a gate.

## A trial line

```
subject | probe | want | note
repo:https://github.com/pallets/markupsafe@3.0.2 | run: PYTHONPATH=src python -m pytest -q | exit 0; has \d+ passed | a tag passes its tests
```

- **subject**: what is tested. Lines with the same subject share one copy, in file order.
- **probe**: what is done to it.
- **want**: judges separated by `;`. Every one of them must hold.
- **note**: why the line exists.

A `|` inside a field is written `\|`, and a `;` inside a want is written `\;`.

## Plug-ins

Each kind is one file. A new kind is one new file, with no change to the runner.

| folder | a file has | there now |
|---|---|---|
| `subjects/` | `make(spec, into) -> Path` | `repo` (any path or git URL, `@rev`; no remote, so nothing can push), `claude` (a fresh workspace with a stack applied) |
| `probes/` | `run(subject, text) -> dict` | `run` (shell command: exit, out, ms, bytes, changed), `claude` (one tool call by a real session through `benchGHM.replay`; spends tokens) |
| `judges/` | `judge(seen, arg) -> (ok, said)` | `exit`, `has`, `lacks`, `under`, `changed`, `is` |

## Trials here

- `trials/githubmaster.txt`: GithubMaster tested as a plain repo, on a clean clone of what is committed.
- `trials/markupsafe.txt`: a public repo unrelated to GithubMaster, which proves the lab is not tied to it.
