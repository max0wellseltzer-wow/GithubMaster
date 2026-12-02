No `config/README.md` exists (the read returned "File does not exist"), so below is a full README rather than a diff.

I can't list folders with the tools I have, so I found the files by guessing names. These exist: `checks.txt`, `twins-allowed.txt`, `stack.txt`. These do not: `repos.txt`, `skills.txt`, `do-not-edit.txt`, `index.js`, `config.json`, `README.md`. Whether `config/` holds any other file is **NOT CHECKED**.

```markdown
# config/

GithubMaster's own settings: the check list that must pass before a session ends or a commit lands, the twins
Max allowed, and the stacks applied to this repo. These are GithubMaster's own copies, not the ones a stack
puts on a workspace.

## What is here

| File | What it is for |
|---|---|
| `checks.txt` | the gate's list: one command per line, run from the repo root, each must exit 0 at session end and before every commit. Only Max changes it |
| `twins-allowed.txt` | one name, file or folder pattern per line: a twin (a second copy) Max decided to allow, so the dupes guard and check let it pass. Only Max changes it |
| `stack.txt` | the stacks applied to this repo (today: `handoff`), so `applyGHM.py` can apply them again. Written by the installer |

Sessions cannot edit `checks.txt` or `twins-allowed.txt`: `.claude/settings.json` denies Edit and Write on both.

## How to run it

    python -S -B loadout/checks/gate/gate.base/check_gate.py --list   # print the commands in checks.txt
    python -S -B loadout/checks/gate/gate.base/check_gate.py --run    # run them all now; exit 1 on a failure
    python loadout/applyGHM.py .                                      # apply the stacks in stack.txt again

Once per clone, by Max, so git runs the list before every commit: `git config core.hooksPath .githooks`

## What depends on it

| Reader | Reads | When |
|---|---|---|
| `loadout/checks/gate/gate.base/check_gate.py` | `checks.txt` | Stop hook in `.claude/settings.json`, and `--run` |
| `.githooks/pre-commit` | `checks.txt` (through `check_gate.py --run`) | every commit, once `core.hooksPath` is set |
| `loadout/checks/dupes/dupes.clones/dupes_check.py` | `twins-allowed.txt` | first line of `checks.txt` (`--all`) |
| `loadout/applyGHM.py` | `stack.txt` | the update: `applyGHM.py <repo>` |
| `.claude/settings.json` | protects `checks.txt` and `twins-allowed.txt` | every session |
```

Where each line comes from:
- **`checks.txt`**: its header says one command per line, run from the root, each must exit 0, and only Max edits it (`config/checks.txt:1-2`). Its commands are the dupes check `--all` (`:4`), the island check `--strict` (`:6`), bench selftests (`:8`), the `core.hooksPath` check (`:10`), and the makeGHM and lookGHM selftests (`:13-14`).
- **`twins-allowed.txt`**: its header is at `config/twins-allowed.txt:1`. It allows one entry, `workshop/research/2026-11-25_harness-stacking/fixtures` (`:2`). The dupes check reads it (`loadout/checks/dupes/dupes.clones/dupes_check.py:17`).
- **`stack.txt`**: its header names `applyGHM.py` (`config/stack.txt:1`) and it lists one stack, `handoff` (`:2`). That stack is `packet.state` plus `cache.handoff` (`loadout/stacks/handoff.txt:6-7`).
- **The gate script**: its flags (Stop, `--run`, `--list`) are at `loadout/checks/gate/gate.base/check_gate.py:4-12`. It reads `CHECKS = "config/checks.txt"` (`:33`). A session is sent back at most 8 times (`:35`).
- **The commit hook**: `.githooks/pre-commit:4` runs `check_gate.py --run`.
- **`.claude/settings.json`**: the deny rules for both files are at `:5-8`, the Stop hook that runs the gate at `:231`, and the deny on `git config*core.hooksPath*` at `:15`.
- **Root README**: it describes `config/` as "check list and allowed twins. Max's; sessions cannot edit them" (`README.md:84`). The one-time `core.hooksPath` step is at `README.md:381`.

Things you may want to fix:
1. **`README.md:84` leaves out `stack.txt`.** It also says "sessions cannot edit them", but `.claude/settings.json` only denies `checks.txt` and `twins-allowed.txt`. `stack.txt` is not protected.
2. **`config/stack.txt:1` contains a fixed path from this machine** (`/home/user/GithubMaster/loadout/applyGHM.py`). That's why the README above uses a relative command instead.
3. **`check_gate.py:16` says the file is listed in `config/do-not-edit.txt`, but that file does not exist here.** Whether it exists in workspaces where the gate is installed is NOT CHECKED.
4. **Not checked:** whether the island check (`rebuild.island`) or `applyGHM.py` read any other `config/` file. I didn't open either file, so the `applyGHM.py → stack.txt` row rests on the file headers and `README.md:211-213`.
