There is no README in `loadout/kits/find/recall/recall.focus/` (reading `README.md` there returned "File does not exist"), so below is a full file rather than a diff.

One thing to know before adding it: the root README says *"Each file's docstring is its documentation; there is no second page per piece."* (`README.md:123`). This README would go against that rule. The draft only points to the docstrings and does not restate them.

```markdown
# recall.focus

Each prompt gets the few memory passages that match it, verbatim, added after it: a small context built per
question, so the memory is never read whole. The full account (cost, quality floor, kill test, real-data result)
is install.py's docstring; how passages are ranked and packed is recall_focus.py's docstring.

## Files

| File | What it is for |
|---|---|
| `install.py` | Installs the piece into a repo: writes `.claude/hooks/focus.py` from longrun's page, copies `recall_focus.py`, adds the UserPromptSubmit hook, merges `paths` into `.claude/recall.json`. Also `--selftest`. |
| `recall_focus.py` | The UserPromptSubmit hook: ranks the memory sections against the prompt and adds the best ones, under the budget (default 1,350), as `additionalContext`. |
| `readme.sample` | GithubMaster's README frozen on 2026-11-30, used only as the selftest's memory, so the test does not break when the live README changes. |

## Run it

    python loadout/kits/find/recall/recall.focus/install.py <repo> [--path <file or folder> ...]
    python loadout/kits/find/recall/recall.focus/install.py --selftest

With no `--path` it searches `memory/` (memory.base's folder). A path not inside the repo is refused before
anything is written. Running it again adds paths and keeps the ones already there.

What it needs:
- `loadout/settings_merge.py`
- `workshop/vaults/languages/longrun.md`: its `## scripts/focus.py` python block is the only copy of focus.py.

In the repo it is installed into, it writes:
- `.claude/hooks/focus.py`
- `.claude/hooks/recall_focus.py`
- `.claude/recall.json`
- a UserPromptSubmit entry in `.claude/settings.json`

## What depends on it

- `recall.situate`: its installer loads this piece's `install.py`, calls `install()`, then sets `"situate"` in recall.json.
- `recall.sugram`: its installer loads this piece's `install.py`, uses `focus_source()`, and adds `"glossary"` to recall.json.
- `recall_focus.py` imports `situate` or `sugram` when recall.json asks for them.
- No stack lists it.
- `benchGHM.py --selftests`, a line in `config/checks.txt`, runs every piece's own selftest, so it presumably runs this one too.
```

## What each claim rests on

**Files and what they do**
- What the piece does, and both commands: `recall.focus/install.py:1-5`.
- What the installer writes and where: `install.py:7-11` and `install.py:70-75`.
- Default path `memory/`, refusal of paths outside the repo, merging on a second run: `install.py:58`, `66-69`.
- Needs `settings_merge` and longrun's page: `install.py:38-42`, `50`.
- `readme.sample` is the selftest's frozen README: `install.py:43`, `79-81`. Its first lines are a copy of the root README: `readme.sample:1-4`.

**The hook**
- Budget 1,350 and the `additionalContext` output: `recall_focus.py:82-85`.
- Imports `situate` or `sugram` when recall.json says so: `recall_focus.py:40-47`.

**What depends on it**
- recall.situate: `recall.situate/install.py:36`, `40-42`.
- recall.sugram: `recall.sugram/install.py:41`, `48`.
- No stack lists it: its row in the "in stacks" column is empty (`workshop/maps/PIECES.md:68`).
- Selftests run by the checks: `config/checks.txt:7-8`.

## NOT CHECKED
- **Whether the folder holds more than these three files.** I can't list the directory, so I only found the files I guessed by name (`install.py`, `recall_focus.py`, `readme.sample`).
- **Whether any preset in `loadout/presets/` names `recall.focus`.** I couldn't search; the root README's `solo-recall` row does not say.
- **Whether `benchGHM.py --selftests` really runs this piece's `--selftest`.** I didn't read `benchGHM.py`.
- **Lines 223–382 of the root `README.md` and lines 106–224 of `PIECES.md`.** I didn't read them, so any other mention of recall.focus in those parts is not covered.
