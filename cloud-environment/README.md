# cloud-environment

A copy of the Claude cloud environment "GithubMaster research", kept here because
the environment itself lives on Anthropic's servers and can be changed by a click
nobody reads. If it is not in this repo, it is not safe.

## What is where

| Path | Holds |
|---|---|
| `CHANGELOG.md` | one line per version: date, what changed, who asked, why |
| `versions/vNNN_YYYY-MM-DD/` | one full copy of the environment at that version |
| `versions/.../setup-script.sh` | the setup script, exact |
| `versions/.../network.md` | network access, switches, allowed hosts |
| `versions/.../variables.md` | environment variable names (values when known and not secret) |

The newest version folder is the current environment.

## Rules

1. Never edit or delete an old version folder. Old versions are the undo.
2. Every change to the environment makes a new version folder: copy the newest, change the copy, number it one higher.
3. Add one line to `CHANGELOG.md` for it.
4. Commit and push in the same session as the environment change. Not pushed means not done.
5. Never write a secret (key, token, password) in this folder.

## Undo a bad change

1. Open the version folder you want back.
2. claude.ai, Code, environment "GithubMaster research", settings.
3. Paste that version's setup script, hosts and variables into the settings. Save.
4. Make a new version folder recording the undo (rule 2), so the history stays whole.
