I couldn't list the folder: Read can only open files, and opening the folder itself fails with `EISDIR`. I tried `README.md` in that folder and got "File does not exist", so below is a new file, not a diff. The file list covers only the five files I guessed and opened, so the folder may hold others.

One thing to decide before adding it: the top-level `README.md:123` says *"Each file's docstring is its documentation; there is no second page per piece."* A README here would go against that rule.

## Proposed `loadout/kits/limit/subagents/subagents.lean/README.md`

````markdown
# subagents.lean

Two helper types that start small, because a helper's start is mostly its tool list (install.py:1).
The installer copies agent files into `<repo>/.claude/agents/`. A session started after that can pick them as a
`subagent_type` (install.py:7-8, 38).

By default only the apex pair is installed. The lean pair comes only with `--with-lean`, because both pairs do the
same jobs and the lean pair's descriptions cost about 80 tokens in every request (install.py:16-18, 41).

## Files

| File | What it is for |
|---|---|
| `install.py` | Copies the agent files into `<repo>/.claude/agents/`, and leaves alone any file already there with different text (install.py:37-48); `--selftest` checks the agent files and the install (install.py:51-69) |
| `apex-reader.md` | Default read-only helper: Read, Grep, Glob, Bash on haiku, with x-apex rules (all Greps in turn 1, all Reads of 80 lines or fewer in turn 2, end with one RESULT line) (apex-reader.md:2-12) |
| `apex-worker.md` | Default editing helper: the same tools plus Edit and Write, on sonnet; x-apex rules with turn 3 for edits and turn 4 for running the check once (apex-worker.md:2-12) |
| `lean-reader.md` | Older read-only helper with a small start (no MCP or web tools), on haiku; installed only with `--with-lean` (lean-reader.md:2-5) |
| `lean-worker.md` | Older editing helper with a small start, on sonnet; installed only with `--with-lean` (lean-worker.md:2-5) |

## Run

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.lean/install.py <repo>
    python <GithubMaster>/loadout/kits/limit/subagents/subagents.lean/install.py <repo> --with-lean   # also lean-reader/-worker
    python install.py --selftest

Safe to run again (install.py:22). Any other argument prints the docstring and exits (install.py:77-78).

The helpers have no web, MCP or Agent tools (install.py:57). For a task that needs those, use general-purpose
(install.py:14-15).

## Measured

lean-reader against general-purpose: 5 runs each, haiku, 5/5 right, median 3,515 units against 22,708 (-85%).
Wide reading: median 27k units against 50k (-45%) (install.py:9-14). The apex pair has not been measured on its
own as a helper (install.py:20-21).

## What depends on it

- Preset `lean-long` lists it among its pieces (loadout/presets/use/lean-long.json:21). Step 3 of that preset's
  workflow names apex-reader and apex-worker as its helpers (lean-long.json:58).
- No stack lists it (workshop/maps/PIECES.md:118, "in stacks" column empty).
- Bench arms that name lean-reader in their steps pass `--with-lean` (install.py:17-18).
- Its sibling `subagents.base` is a different piece (PIECES.md:117).
````

## Findings and gaps

- **Possibly out of date:** `lean-long.json:50` explains `subagents.lean` with the lean-reader numbers. That entry is in the preset's `judged` section, which explains why each lever is there. But the piece now installs the apex pair by default, and that preset's step 3 names apex helpers (`lean-long.json:58`). The apex pair is listed as not yet measured (install.py:20-21).
- `lean-skeleton.json:5-20` and `solo-recall.json:4-14` do not list `subagents.lean`.
- NOT CHECKED: whether the folder holds files besides the five I opened.
- NOT CHECKED: which bench arms or other presets use this piece or pass `--with-lean`. I did not open `lean-short`, `lean-bone`, `lean-lang`, `lean-deep`, `deep-read`, `ship-guarded`, or `presets/experiments/*`.
- NOT CHECKED: whether `--selftest` passes. I couldn't run it.
