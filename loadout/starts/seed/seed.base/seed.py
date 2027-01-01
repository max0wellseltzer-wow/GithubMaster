"""seed - start a repo that needs nothing afterwards.

    python <GithubMaster>/loadout/starts/seed/seed.base/seed.py C:/<folder> --purpose "<one sentence>"
    python <GithubMaster>/loadout/starts/seed/seed.base/seed.py C:/<folder> --update      # refresh the guard only
    python <GithubMaster>/loadout/starts/seed/seed.base/seed.py C:/<folder> --add <package> --purpose "<one sentence>"
                                                                                           # a second package, with its own tests
    python <GithubMaster>/loadout/starts/seed/seed.base/seed.py --selftest                # prove it, in a temp folder

One file, by design. Every byte a new repo gets is in this file, so there is no
skeleton directory to drift out of step with the script that copies it, and no way to
half-install. Seventeen files land, all of them stdlib-only, and none of them refers
to this preset again: once a repo is seeded it does not care whether <GithubMaster>
still exists, moved, or changed. That is the only honest way to stop depending on a
future version of a preset - do not depend on the present one either.

What it refuses to do: commit, push, create a GitHub repo, install anything, or reach
the network. It writes files and runs `git init`.

Studied first: the two presets this one followed, repo-kit (the tool setup; now
workshop/archived) and project-kit (the layout; now starts/project/project.base). What
is kept from them: the layout numbering, the one-plan rule, the handoff note, the
proof-of-done rule, the protected-path list, the startup-cost budget and the stray-file
sweep. What is dropped: the second hook file, the skeleton directory, the Obsidian and
graphify wiring (apply the `knowing` stack for it; the seed works without it), and every
absolute path that pointed outside the repo.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SEED_VERSION = "seed/1"

# --------------------------------------------------------------------------- guard
# The whole protection, in one file, in the repo it protects. Stdlib only. No import
# from this preset, so it keeps working if the preset is deleted.

# The guard is <GithubMaster>/loadout/guards/layout/guard.py, the one layout guard every workspace
# gets. Seed copies it into the repo, which then needs nothing here.
GUARD = (Path(__file__).resolve().parents[3] / "guards" / "layout" / "guard.py").read_text(encoding="utf-8")

# --------------------------------------------------------------------------- check

CHECK = '''"""The one gate. Run it before finishing; the Stop hook runs it too.

    python tools/check.py

Three checks, cheapest first: the layout, the startup cost, and the tests. Each one
prints a line and the exit code is what matters. Nothing here trusts a claim: "done"
means a test ran.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name: str = "guard"):
    """Import the guard. A module that exits on import is a dead guard, not a success."""
    hook = ROOT / ".claude" / "guard.py"
    spec = importlib.util.spec_from_file_location(name, hook)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except SystemExit:
        raise RuntimeError("the guard exits on import - it has been replaced or disabled")
    return module


def stamp_matches() -> tuple:
    """Hash the guard here, with no import. Catches a guard that cannot even be imported."""
    hook = ROOT / ".claude" / "guard.py"
    stamp = ROOT / ".claude" / "guard.sha256"
    if not hook.is_file():
        return False, "there is no .claude/guard.py: nothing refuses anything"
    if not stamp.is_file():
        return False, "there is no .claude/guard.sha256, so the guard could be swapped unseen"
    want = stamp.read_text(encoding="utf-8").strip()
    got = hashlib.sha256(hook.read_bytes()).hexdigest()
    if want != got:
        return False, ("the guard does not match its stamp. If you changed it on purpose, "
                       "re-stamp with seed.py --update; if not, restore it.")
    return True, "the guard is byte-for-byte the one that was stamped"


def check_layout(hook) -> tuple:
    stray, misplaced = hook.sweep(), hook.audit()
    if stray or misplaced:
        parts = []
        if stray:
            parts.append(str(len(stray)) + " new: " + ", ".join(stray[:5]))
        if misplaced:
            parts.append(str(len(misplaced)) + " committed: " + ", ".join(misplaced[:5]))
        return False, "outside the layout - " + "; ".join(parts)
    return True, "nothing outside the layout, new or committed"


# A guard that crashes or has been neutered fails OPEN: every protection silently
# disappears and nothing says so. The corpus below checks the guard's logic in-process;
# these two payloads answer the one thing it cannot - whether the hook really runs and
# really emits a refusal. Two is enough; more would be spawns proving the same point.
BATTERY = (
    ("a file at the root", {"tool_name": "Write", "tool_input": {
        "file_path": "NOTES.md", "content": "x"}}),
)
ALLOWED = (
    ("a module in src", {"tool_name": "Write", "tool_input": {
        "file_path": "src/PKG/thing.py", "content": "x"}}),
)


def portable_corpus(live) -> int:
    """The corpus cases every system runs: the Windows-only drive cases are left out, so the count reads the same
    everywhere (an older guard has no DRIVE_SHELL)."""
    return (len(live.REFUSE_SHELL) + len(live.ALLOW_SHELL) + len(live.FOLDER_SHELL)
            - len(getattr(live, "DRIVE_SHELL", ())))


def check_guard() -> tuple:
    """Is it the guard that was stamped, does its logic hold, and does the hook run?

    In that order, and the first question is answered without importing anything, so a
    guard that cannot be imported is caught rather than mistaken for a pass.
    """
    ok, detail = stamp_matches()
    if not ok:
        return False, detail
    try:
        live = load("guard_live")
    except RuntimeError as exc:
        return False, str(exc)
    except Exception as exc:
        return False, "the guard will not import: " + type(exc).__name__ + ": " + str(exc)[:70]
    broken = live.self_check()
    if broken:
        return False, "the guard's own corpus fails: " + "; ".join(broken[:3])
    hook = ROOT / ".claude" / "guard.py"
    package = sorted(p.name for p in (ROOT / "src").iterdir() if p.is_dir()) if (ROOT / "src").is_dir() else []
    wrong = []
    for label, payload in BATTERY + ALLOWED:
        body = json.loads(json.dumps(payload).replace("PKG", package[0] if package else "pkg"))
        target = body["tool_input"].get("file_path")
        if target:
            body["tool_input"]["file_path"] = str(ROOT / target)
        done = subprocess.run([sys.executable, "-B", str(hook)], cwd=ROOT,
                              input=json.dumps(body), capture_output=True, text=True)
        if done.returncode != 0:
            return False, "the guard crashed on " + label + ": " + done.stderr.strip()[-90:]
        refused = "deny" in done.stdout
        should = any(label == name for name, _ in BATTERY)
        if refused != should:
            wrong.append(("allowed " if should else "refused ") + label)
    if wrong:
        return False, "the guard is not working: " + "; ".join(wrong)
    return True, ("stamp matches, corpus of " + str(portable_corpus(live))
                  + " holds, and it refuses " + str(len(BATTERY)) + " live payloads")


def check_startup(hook) -> tuple:
    total, allowed = hook.startup_load(), hook.STARTUP_BUDGET
    line = str(total) + " of " + str(allowed) + " bytes read before a session starts"
    return total <= allowed, line if total <= allowed else line + " - OVER"


def check_tests() -> tuple:
    scripts = sorted((ROOT / "tests").glob("test_*.py"))
    if not scripts:
        return False, "no tests/test_*.py to run"
    for script in scripts:            # every package's script (seed.py --add makes a second): one failing stops the gate
        done = subprocess.run([sys.executable, "-B", str(script)], cwd=ROOT,
                              capture_output=True, text=True)
        tail = (done.stdout + done.stderr).strip().splitlines()
        if done.returncode != 0:
            return False, script.name + ": " + (tail[-1] if tail else "no output")
    return True, (tail[-1] if tail else "no output") if len(scripts) == 1 else str(len(scripts)) + " test scripts pass"


def main() -> int:
    # The guard first: every other check calls into it, so a gate that leans on an
    # untrustworthy guard is not a gate.
    verdict = check_guard()
    results = [("guard", *verdict)]
    if verdict[0]:
        hook = load()
        results += [("layout", *check_layout(hook)),
                    ("startup", *check_startup(hook)),
                    ("tests", *check_tests())]
    bad = []
    for name, ok, detail in results:
        print("== " + name + ": " + ("OK" if ok else "FAILED"))
        print("   " + detail)
        if not ok:
            bad.append(name)
    if bad:
        print("\\nCHECK FAILED: " + ", ".join(bad))
        return 1
    print("\\nALL CHECKS PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''

# ---------------------------------------------------------------------- the files

FILES = {
    "README.md": '''# PROJNAME

PROJPURPOSE

## Start here
1. Before finishing, `python tools/check.py` must print ALL CHECKS PASS (the Stop hook runs it). A plan
   item is done only when marked `[x]` with the test that proves it. A CLAUDE.md, if any, is PROJOWNER's own;
   `.claude/hooks/rule_guard.py` keeps sessions from writing one.
2. `docs/60-plans/ACTIVE.md` - the one plan.
3. The newest file in `docs/80-sessions/handoffs/` - what the last session did.
4. A folder's own `README.md` names what is in it. Read that before opening files.

## Layout
| folder | holds |
|---|---|
| `src/PROJNAME/` | the code, one package |
| `tests/` | `test_PROJNAME.py` - one stdlib script, prints `PROJUPPER TESTS PASS` |
| `tools/` | `check.py`, the one gate |
| `config/` | settings; `do-not-edit.txt` and `allowed-new.txt` bind the guard |
| `data/` | `raw/` never edited, `derived/` rebuildable (both out of git), `results/` kept |
| `docs/` | numbered by kind; the one plan is `docs/60-plans/ACTIVE.md` |
| `scratch/` | the messy place: any name, no rules, never required reading |

## Commands
```
python tools/check.py
python tests/test_PROJNAME.py
```

Seeded PROJDATE by SEEDVERSION. Nothing in this repo refers to the preset that made it.
''',

    ".gitattributes": '''# One line, and no diff ever churns on line endings again.
* text=auto eol=lf
''',

    ".gitignore": '''__pycache__/
*.pyc
.pytest_cache/
.venv/
graphify-out/
data/raw/*
!data/raw/.gitkeep
data/derived/*
!data/derived/.gitkeep
''',

    "config/do-not-edit.txt": '''# One glob per line, relative to the repo root. .claude/guard.py refuses any edit to a
# path listed here, and the owner is the only one who changes this list.
config/do-not-edit.txt
.claude/guard.py
.claude/settings.json
''',

    "config/allowed-new.txt": '''# Extra places a new file may go, one glob per line, on top of the layout the guard
# already allows. Leave it empty unless this repo is shaped differently.
''',

    "config/README.md": '''# config

Settings. Data, never code.

| file | what it binds |
|---|---|
| `do-not-edit.txt` | paths `.claude/guard.py` refuses to edit. The owner's list |
| `allowed-new.txt` | extra places a new file may go, on top of the built-in layout |
''',

    "src/PROJNAME/__init__.py": '''"""PROJNAME - PROJPURPOSE"""

__version__ = "0.1.0"
''',

    "src/PROJNAME/core.py": '''"""The first real module. Replace this; it exists so the tests have something to run."""

from __future__ import annotations


def ready() -> bool:
    """True when the package imports and runs. The thinnest working path there is."""
    return True
''',

    "src/PROJNAME/README.md": '''# PROJNAME

| file | what it is |
|---|---|
| `__init__.py` | the package and its version |
| `core.py` | the first module; `ready()` is the thin working path the tests check |

This table names every module in the folder. Keep it that way: `tools/check.py` is the
gate, and a session that cannot find a module here will open ten files looking for it.
''',

    "tests/test_PROJNAME.py": '''"""Every test, one stdlib script. Prints PROJUPPER TESTS PASS and exits 0, or fails loudly.

    python tests/test_PROJNAME.py

No framework on purpose: a test suite that needs an install is a test suite that does not
run on a fresh machine. Add a function, add it to CASES, keep each one a single claim.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PROJNAME import core                                            # noqa: E402


def the_package_imports_and_runs():
    assert core.ready() is True


def load_guard():
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location("guard", root / ".claude" / "guard.py")
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    return guard


def the_guard_knows_the_layout():
    guard = load_guard()
    assert guard.inside_layout("src/PROJNAME/core.py")
    assert guard.inside_layout("scratch/anything.txt")
    assert not guard.inside_layout("NOTES.md")
    assert not guard.inside_layout("junk/thing.py")


def the_guards_own_corpus_holds():
    """Every way a file has ever got past the guard, checked in this repo's own suite.

    The corpus lives in .claude/guard.py, so this keeps working with no preset present.
    """
    problems = load_guard().self_check()
    assert not problems, "; ".join(problems)


def the_guard_has_not_been_quietly_changed():
    guard = load_guard()
    stamp = guard.stamped()
    assert stamp, "no .claude/guard.sha256 - the guard could be swapped unnoticed"
    assert stamp == guard.actual_hash(), (
        "the guard does not match its stamp; re-stamp with seed.py --update if deliberate")


CASES = (the_package_imports_and_runs, the_guard_knows_the_layout,
         the_guards_own_corpus_holds, the_guard_has_not_been_quietly_changed)


def main() -> int:
    failed = []
    for case in CASES:
        try:
            case()
        except AssertionError as exc:
            failed.append(case.__name__ + ": " + (str(exc) or "assertion failed"))
        except Exception as exc:
            failed.append(case.__name__ + ": " + type(exc).__name__ + ": " + str(exc))
    for line in failed:
        print("FAIL " + line, file=sys.stderr)
    if failed:
        print(str(len(failed)) + " of " + str(len(CASES)) + " failed", file=sys.stderr)
        return 1
    print("PROJUPPER TESTS PASS (" + str(len(CASES)) + " cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
''',

    "tests/README.md": '''# tests

One script, `test_PROJNAME.py`, standard library only. It prints `PROJUPPER TESTS PASS`
and exits 0, or prints each failure and exits 1. `tools/check.py` runs it.

No framework on purpose: a suite that needs an install is a suite that does not run on a
fresh machine. Add a function, add it to `CASES`, keep each case to a single claim.
''',

    "tools/README.md": '''# tools

Scripts. None of them is imported by the package.

| file | what it does |
|---|---|
| `check.py` | the one gate: the layout, the startup cost, the tests |

Run `python tools/check.py` before finishing. The Stop hook runs it too, and exits 2 until
it passes.
''',

    "docs/README.md": '''# docs

The map. Numbered by kind. A new numbered folder is the owner's call.

Two folders exist because they are in use. The rest are made the first time something
belongs in one - an empty folder is a promise, not a file.

| folder | holds |
|---|---|
| `50-decisions/` | the owner's rulings, in their words, one line each in that folder's README |
| `60-plans/` | `ACTIVE.md`, the one plan. A second plan file is a mistake |
| `80-sessions/handoffs/` | what a session did, `YYYY-MM-DD_HHMM_title.md`, under 3 KB |
| `20-how-to/` | steps for one task |
| `30-reference/` | exact facts to look up |
| `40-explanation/` | why something is the way it is |
| `70-research/` | `ideas/`, `preregistrations/`, `findings/` |
| `90-archive/` | a replaced file, under `YYYY-MM/` |

The newest handoff is printed at session start, so keep it short and keep it true.
''',

    "docs/60-plans/ACTIVE.md": '''# The plan

One plan, one file. A line is done only when it is marked `[x]` and names the test that
proves it. `python tools/check.py` runs the tests; nothing is done because a session says
it is.

## Done
- [x] The repo stands up: the package imports, the guard knows the layout, and a commit
  message is not read as a command. proof: tests/test_PROJNAME.py

## Next, in order
- [ ] Say what this is for in one paragraph in `README.md`, replacing the seeded line.
- [ ] Replace `src/PROJNAME/core.py` with the first real thing, and add its test case.
- [ ] Write the first ruling in `docs/50-decisions/` the first time a choice is made that
      a later session would otherwise reopen.

## Not doing
- Building a second feature before the first one works end to end.
''',

    "docs/50-decisions/README.md": '''# Decisions

The owner's rulings, in their words. One line each, here.

| file | the ruling |
|---|---|

Nothing in this folder is a session's to write. Quote, do not paraphrase, and add the path
to `config/do-not-edit.txt` once a ruling is settled.
''',

    "docs/80-sessions/handoffs/PROJSTAMP_seeded.md": '''# Seeded

PROJNAME was seeded PROJDATE PROJTIME by SEEDVERSION. Nothing has been built yet.

`python tools/check.py` passes: the layout is clean, startup cost is inside its budget, and
`tests/test_PROJNAME.py` prints `PROJUPPER TESTS PASS`.

## What is here
Seventeen files and nothing else. The package is `src/PROJNAME/` with `core.ready()` as the
thin working path. Tests are one stdlib script. `.claude/guard.py` is the whole protection
in one file and refers to no preset, so this repo does not care whether the preset that
made it still exists.

## What is not done
Everything. `README.md` still carries the seeded purpose line, `core.py` is a placeholder,
and `docs/50-decisions/` is empty.

## Traps
- A new file outside `src/`, `tests/`, `tools/`, `config/`, `docs/<numbered>/`, `scratch/`
  or `data/` is refused by the hook. Put working files in `scratch/`.
- `README.md` and this handoff are read into every session. The hook refuses an
  edit that grows them past their budget; shrinking is always allowed.
- The session cannot end with a stray file. The Stop hook sweeps and exits 2.
''',

    "scratch/README.md": '''# scratch

The messy place. Any name, any depth, no rules, never required reading. Nothing in the
package may depend on anything here.

A file moves out of scratch when a later session will need it: a result that changes what
is done, a fact that keeps being looked up, or code something imports.
''',

    "data/README.md": '''# data

| folder | rule |
|---|---|
| `raw/` | arrives from outside, never edited, not in git |
| `derived/` | anything code can rebuild, not in git |
| `results/` | what a run produced and is worth keeping, in git |
''',
}

# Only the folders .gitignore needs a keeper in. Every other folder in the layout is made
# the first time something belongs in it: an empty folder is a promise, not a file.
EMPTY_DIRS = ("data/raw", "data/derived", "data/results")

# Things that cannot be taken back, refused before auto mode's classifier sees them.
DENY = [
    "Read(./.env)", "Read(./.env.*)", "Read(**/.env)", "Read(**/.env.*)",
    "Read(**/*.pem)", "Read(**/*.key)", "Read(~/.ssh/**)",
    "Bash(git push --force*)", "Bash(git push -f*)", "Bash(git push * --force*)",
    "Bash(git push * -f*)", "Bash(git push --delete*)", "Bash(git push --mirror*)",
    "Bash(git reset --hard*)", "Bash(git clean -f*)",
    # the whole folder only, as deny.base writes them: `.*` also refused one file (`git restore .gitignore`)
    "Bash(git checkout -- .)", "Bash(git checkout -- . *)", "Bash(git checkout -- ./)", "Bash(git checkout -- ./ *)",
    "Bash(git checkout -- ..)", "Bash(git checkout -- .. *)", "Bash(git checkout -- ../)",
    "Bash(git restore .)", "Bash(git restore . *)", "Bash(git restore ./)", "Bash(git restore ./ *)",
    "Bash(git restore ..)", "Bash(git restore .. *)", "Bash(git restore ../)",
    "Bash(git stash drop*)", "Bash(git stash clear*)",
    "Bash(git filter-branch*)", "Bash(git filter-repo*)", "Bash(gh repo delete*)",
    "Bash(rm -rf*)", "Bash(rmdir /s*)", "Bash(del /f*)",
    # The guard and its lists are the owner's. A protection a session can rewrite is a
    # preference, and the hook that denies this cannot be the only thing denying it.
    # (An Edit rule covers every tool that edits; Claude Code matches no Write(path) rule and warns of each at start.)
    "Edit(.claude/guard.py)", "Edit(.claude/settings.json)", "Edit(config/do-not-edit.txt)",
]


def settings() -> dict:
    hook = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/guard.py"'
    return {
        "$schema": "https://json.schemastore.org/claude-code-settings.json",
        "permissions": {"deny": DENY},
        "hooks": {
            "SessionStart": [{"hooks": [{"type": "command", "command": hook + " --start"}]}],
            "Stop": [{"hooks": [{"type": "command", "command": hook + " --stop"}]}],
            "PreToolUse": [
                {"matcher": "Edit|Write|MultiEdit|NotebookEdit",
                 "hooks": [{"type": "command", "command": hook}]},
                {"matcher": "Bash", "hooks": [{"type": "command", "command": hook}]},
                {"matcher": "Read", "hooks": [{"type": "command", "command": hook}]},
            ],
        },
    }


# ------------------------------------------------------------------------- seeding

NAME_OK = re.compile(r"^[a-z][a-z0-9_]*$")


def fill(text: str, values: dict) -> str:
    for key in ("PROJUPPER", "PROJNAME", "PROJPURPOSE", "PROJDATE", "PROJTIME",
                "PROJSTAMP", "SEEDVERSION", "PROJOWNER"):
        text = text.replace(key, values[key])
    return text


def values_for(package: str, purpose: str) -> dict:
    now = dt.datetime.now()
    return {"PROJNAME": package, "PROJUPPER": package.upper(), "PROJPURPOSE": purpose,
            "PROJDATE": now.strftime("%Y-%m-%d"), "PROJTIME": now.strftime("%H:%M"),
            "PROJSTAMP": now.strftime("%Y-%m-%d_%H%M"), "SEEDVERSION": SEED_VERSION,
            "PROJOWNER": sibling("settings_merge", ".").owner()}   # what this PC's owner is called


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def install_guard(repo: Path) -> None:
    """The guard, its stamp, the settings, the gate. Also the whole of --update."""
    import hashlib

    guard = repo / ".claude" / "guard.py"
    write(guard, GUARD)
    write(repo / ".claude" / "guard.sha256",
          hashlib.sha256(guard.read_bytes()).hexdigest() + "\n")
    wanted = settings()
    sibling("settings_merge", ".").merge(
        repo, wanted["hooks"], wanted["permissions"]["deny"])   # adds; never drops a stacked piece's hooks
    write(repo / "tools" / "check.py", CHECK)
    rule_guard().install(repo)   # no rule files; protected files checked by git each Stop (Max, 2026-11-14)
    sibling("install", "kits/limit/breath/breath.ladder").install(repo)   # save points: commit, push, merge (Max, 2026-12-05)


def rule_guard():
    """rule_guard.py from <GithubMaster>/loadout/guards/rules/rules.base/rule_guard.py. Copied into the repo, so the
    seeded repo still needs no preset afterwards."""
    return sibling("rule_guard", "guards/rules/rules.base")


def sibling(name: str, folder: str):
    """A piece from elsewhere in GithubMaster, used while seeding. The seeded repo never imports it."""
    import importlib.util

    source = Path(__file__).resolve().parents[3] / folder / (name + ".py")
    if not source.is_file():
        raise SystemExit("REFUSED: " + str(source) + " is missing; seed installs from there.")
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def seed(folder: Path, purpose: str, package: str, run_git: bool = True) -> list:
    values = values_for(package, purpose)
    made = []
    for relative, text in FILES.items():
        target = repo_path = folder / fill(relative, values)
        write(target, fill(text, values))
        made.append(repo_path.relative_to(folder).as_posix())
    for relative in EMPTY_DIRS:
        write(folder / relative / ".gitkeep", "")
        made.append(relative + "/.gitkeep")
    install_guard(folder)
    made += [".claude/guard.py", ".claude/settings.json", "tools/check.py", ".claude/hooks/rule_guard.py"]
    if run_git and not (folder / ".git").exists():
        # -b main because every GitHub default is main, and renaming later is friction.
        done = subprocess.run(["git", "init", "-q", "-b", "main"], cwd=folder,
                              capture_output=True, text=True)
        if done.returncode != 0:                       # git older than 2.28
            subprocess.run(["git", "init", "-q"], cwd=folder, check=False)
    return sorted(made)


ADDED_TEST = '''"""The tests of PROJNAME, one stdlib script. Prints PROJUPPER TESTS PASS and exits 0, or fails loudly.

    python tests/test_PROJNAME.py

`tools/check.py` runs every tests/test_*.py, so this one is in the gate. Add a function, add it to CASES.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PROJNAME import core                                            # noqa: E402


def the_package_imports_and_runs():
    assert core.ready() is True


CASES = [the_package_imports_and_runs]


def main() -> int:
    failed = 0
    for case in CASES:
        try:
            case()
        except Exception as error:                # a failing case is reported, and the rest still run
            failed += 1
            print("FAIL " + case.__name__ + ": " + repr(error))
    print("PROJUPPER TESTS PASS" if not failed else str(failed) + " FAILED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
'''


def add_package(folder: Path, package: str, purpose: str) -> list:
    """Put a second package into a seeded repo: src/<package>/ and its own test script. Nothing else is
    touched, so the first package, the guard and the settings stay exactly as they were."""
    values = values_for(package, purpose)
    made = []
    for relative in ("src/PROJNAME/__init__.py", "src/PROJNAME/core.py", "src/PROJNAME/README.md"):
        write(folder / fill(relative, values), fill(FILES[relative], values))
        made.append(fill(relative, values))
    write(folder / "tests" / ("test_" + package + ".py"), fill(ADDED_TEST, values))
    return made + ["tests/test_" + package + ".py"]


_WARM: list = []        # loadout/warmrun.py, put here by the selftest only: one `seed` run is one check, no server


def python(command: list, cwd: Path, input: str | None = None, timeout: float | None = None):
    """subprocess.run(command, cwd=, input=, timeout=, capture_output=True, text=True) for a `python -B script`; in the
    selftest, in a child forked from one warm interpreter where that gives the same result (warmrun.py: ~60 ms less a run)."""
    if _WARM and _WARM[0].usable(command, None, None):
        return _WARM[0].shared().run(command, cwd=str(cwd), input=input, timeout=timeout, capture=True)
    return subprocess.run(command, cwd=cwd, input=input, timeout=timeout, capture_output=True, text=True)


def check(folder: Path) -> int:
    done = python([sys.executable, "-B", "tools/check.py"], folder)
    sys.stdout.write(done.stdout)
    sys.stderr.write(done.stderr)
    return done.returncode


def doctor(folder: Path) -> int:
    """Read-only. Works on any repo, seeded or not: what is out of place, and what it costs.

    Nothing here writes, so it is safe to point at a repo that was never seeded - which is
    the point, because the repos that need looking at are the ones that grew without this.
    """
    import hashlib
    import importlib.util

    print("doctor: " + str(folder))
    if not folder.is_dir():
        print("  there is no such folder")
        return 1
    guard = folder / ".claude" / "guard.py"
    if not guard.is_file():
        print("  no .claude/guard.py: this repo is not seeded, so nothing refuses anything.")
        print("  Seed a new one, or copy the guard in with --update after seeding.")
        return 1
    spec = importlib.util.spec_from_file_location("guard_doctor", guard)
    live = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(live)
    except Exception as exc:
        print("  the guard will not import: " + type(exc).__name__ + ": " + str(exc))
        return 1
    stamp = live.stamped()
    now = hashlib.sha256(guard.read_bytes()).hexdigest()
    print("  stamp        " + ("matches" if stamp == now else
                               ("MISSING" if not stamp else "DOES NOT MATCH - the guard changed")))
    problems = live.self_check()
    portable = (len(live.REFUSE_SHELL) + len(live.ALLOW_SHELL) + len(live.FOLDER_SHELL)
                - len(getattr(live, "DRIVE_SHELL", ())))   # the same count on every system, as tools/check.py prints
    print("  corpus       " + ("holds (" + str(portable)
                               + " cases)" if not problems else
                               str(len(problems)) + " FAILING: " + "; ".join(problems[:3])))
    stray, misplaced = live.sweep(), live.audit()
    print("  new files    " + (str(len(stray)) + " outside the layout: " + ", ".join(stray[:6])
                               if stray else "none outside the layout"))
    print("  tracked      " + (str(len(misplaced)) + " outside the layout: "
                               + ", ".join(misplaced[:6]) if misplaced
                               else "none outside the layout"))
    load = live.startup_load()
    print("  startup      " + str(load) + " of " + str(live.STARTUP_BUDGET)
          + " bytes read before a session starts"
          + ("" if load <= live.STARTUP_BUDGET else "  OVER"))
    bad = bool(problems or stray or misplaced or stamp != now or load > live.STARTUP_BUDGET)
    print("  verdict      " + ("something needs attention" if bad else "healthy"))
    return 1 if bad else 0


# ------------------------------------------------------------------------ selftest


def selftest() -> int:
    """Build a repo in a temp folder, try to make a mess in it, and report."""
    import contextlib
    import importlib.util
    import io

    warm = Path(__file__).resolve().parents[3] / "warmrun.py"          # ~40 python runs here: each forked warm, where it can be
    if warm.is_file() and not _WARM:
        spec = importlib.util.spec_from_file_location("warmrun", warm)
        _WARM.append(importlib.util.module_from_spec(spec))
        spec.loader.exec_module(_WARM[0])
    base = Path(tempfile.mkdtemp(prefix="seed-selftest-")).resolve()   # the tool prints the real path of a folder behind a link
    repo = base / "widget"
    problems = []
    try:
        made = seed(repo, "a seed self-test", "widget")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            checked = check(repo)
        if checked != 0:
            problems.append("tools/check.py did not pass on a fresh repo")
        if not said.getvalue().strip():
            problems.append("check() did not pass on what tools/check.py printed")

        denied = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
        if any("git add" in rule for rule in denied):          # retired in deny.base on 2026-12-19; the doctor tells the first session to run it
            problems.append("a fresh repo denies `git add -A`, a rule GithubMaster took back")

        spec = importlib.util.spec_from_file_location("guard", repo / ".claude" / "guard.py")
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)

        def refused(payload) -> bool:
            done = python([sys.executable, "-B", str(repo / ".claude" / "guard.py")], repo, json.dumps(payload))
            if done.returncode != 0:
                problems.append("the guard CRASHED: " + done.stderr.strip()[-100:])
                return False
            return "deny" in done.stdout

        def write_event(relative):
            return {"tool_name": "Write",
                    "tool_input": {"file_path": str(repo / relative), "content": "x"}}

        def bash_event(command):
            return {"tool_name": "Bash", "tool_input": {"command": command}}

        must_refuse = [
            ("a file at the root", write_event("NOTES.md")),
            ("a new top-level folder", write_event("junk/x.py")),
            ("a protected path", {"tool_name": "Edit", "tool_input": {
                "file_path": str(repo / "config" / "do-not-edit.txt"),
                "old_string": "config", "new_string": "x"}}),
            ("the guard itself", {"tool_name": "Edit", "tool_input": {
                "file_path": str(repo / ".claude" / "guard.py"),
                "old_string": "BIG", "new_string": "x"}}),
            ("a shell redirect to the root", bash_event("echo hi > NOTES.md")),
            ("a shell mkdir of a new folder", bash_event("mkdir -p junk")),
            ("a download into the root", bash_event("curl -s http://x -o got.json")),
        ]
        must_allow = [
            ("a module in src", write_event("src/widget/thing.py")),
            ("a file in scratch", write_event("scratch/notes.md")),
            ("a doc in a numbered folder", write_event("docs/30-reference/terms.md")),
            ("shrinking README.md",
             {"tool_name": "Write", "tool_input": {"file_path": str(repo / "README.md"),
                                                   "content": "small"}}),
            ("a commit whose message mentions cp and mv",
             bash_event("git commit -m 'stop cp and mv making a mess'")),
            ("a redirect to /dev/null", bash_event("python tools/check.py > /dev/null")),
            ("plain work", bash_event("git status --porcelain")),
        ]
        for label, payload in must_refuse:
            if not refused(payload):
                problems.append("ALLOWED but must refuse: " + label)
        for label, payload in must_allow:
            if refused(payload):
                problems.append("REFUSED but must allow: " + label)

        spec2 = importlib.util.spec_from_file_location("g2", repo / ".claude" / "guard.py")
        live = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(live)
        corpus = live.self_check()
        if corpus:
            problems.append("the guard's own corpus fails: " + "; ".join(corpus[:3]))
        if live.stamped() != live.actual_hash():
            problems.append("the integrity stamp does not match a freshly written guard")
        told = io.StringIO()
        with contextlib.redirect_stdout(told):
            healthy = doctor(repo)
        if healthy != 0:
            problems.append("--doctor is unhappy with a freshly seeded repo")
        for want in ("doctor: " + str(repo), "stamp        matches", " bytes read before a session starts", "healthy"):
            if want not in told.getvalue():
                problems.append("--doctor did not print " + repr(want))

        (repo / "LEFTOVER.md").write_text("no hook saw this\n", encoding="utf-8")
        (repo / "scratch" / "fine.md").write_text("allowed\n", encoding="utf-8")
        stray = guard.sweep()
        with contextlib.redirect_stdout(io.StringIO()):
            if doctor(repo) != 1:
                problems.append("--doctor called a repo with a stray file healthy")
        if "LEFTOVER.md" not in stray:
            problems.append("the sweep missed a file a script wrote at the root")
        if "scratch/fine.md" in stray:
            problems.append("the sweep flagged an allowed file")
        (repo / "LEFTOVER.md").unlink()
        if guard.sweep():
            problems.append("the sweep still complains after the stray file is gone")

        rule_hook = repo / ".claude" / "hooks" / "rule_guard.py"
        if (repo / "CLAUDE.md").exists():
            problems.append("a seeded repo has a CLAUDE.md")
        wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        if not all("rule_guard.py" in json.dumps(wired["hooks"].get(e, []))
                   for e in ("SessionStart", "PreToolUse", "Stop")):
            problems.append("rule_guard.py is not wired for SessionStart, PreToolUse and Stop")

        def rule_run(mode, payload):
            return python([sys.executable, "-B", str(rule_hook)] + mode, repo, json.dumps(payload))

        if "deny" not in rule_run([], write_event("CLAUDE.md")).stdout:
            problems.append("the rule guard let the editing tools write a CLAUDE.md")
        session = {"session_id": "selftest"}
        rule_run(["--start"], session)
        (repo / "src" / "widget" / "AGENTS.md").write_text("rules\n", encoding="utf-8")
        done = rule_run(["--stop"], session)
        if done.returncode != 2 or "AGENTS.md" not in done.stderr:
            problems.append("the rule guard did not report a shell-made AGENTS.md")
        if not (repo / "src" / "widget" / "AGENTS.md").exists():
            problems.append("the rule guard moved or deleted a rule file it cannot attribute")
        if rule_run(["--stop"], session).returncode != 0:
            problems.append("the rule guard blocked twice on one change")

        pair = base / "pair"                       # --add: a second package, and the gate runs both test scripts
        seed(pair, "two packages", "first_one")
        add_package(pair, "second_one", "the second package")
        if check(pair) != 0:
            problems.append("tools/check.py did not pass after a second package was added")
        (pair / "tests" / "test_second_one.py").write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
        if check(pair) == 0:
            problems.append("the second package's failing tests did not fail the gate")

        guard_file = pair / ".claude" / "guard.py"
        guard_file.write_text(guard_file.read_text(encoding="utf-8") + "\n# edited\n", encoding="utf-8", newline="\n")
        told = io.StringIO()
        with contextlib.redirect_stdout(told):
            if doctor(pair) != 1 or "DOES NOT MATCH" not in told.getvalue():
                problems.append("--doctor called a guard that no longer matches its stamp healthy")

        me = [sys.executable, "-B", str(Path(__file__).resolve())]

        def cli(*words):
            return python([*me, *words], base, timeout=300)

        def want(label, got, code, *inside, text="stdout"):
            said = getattr(got, text)
            if got.returncode != code or any(w not in said for w in inside):
                problems.append(f"command line, {label}: exit {got.returncode}, wanted {code} and {inside}: {said[-200:]!r}")

        cl = base / "cli"
        want("a new repo", cli(str(cl), "--purpose", "a cli check", "--remote", "https://example.invalid/r.git"), 0,
             "seeded ", "SEEDED " + str(cl), "ALL CHECKS PASS", "first read: README.md, then docs/60-plans/ACTIVE.md")
        origin = subprocess.run(["git", "remote", "get-url", "origin"], cwd=cl, capture_output=True, text=True).stdout.strip()
        if origin != "https://example.invalid/r.git":
            problems.append(f"--remote did not set origin: {origin!r}")
        if subprocess.run(["git", "log", "-1"], cwd=cl, capture_output=True, text=True).stdout.strip():
            problems.append("the start committed")
        want("a folder with files", cli(str(cl), "--purpose", "x"), 2, "is not empty", text="stderr")
        want("no purpose", cli(str(base / "nopurpose")), 2, "--purpose is required", text="stderr")
        want("a bad package name", cli(str(base / "badname"), "--purpose", "x", "--name", "9bad"), 2, "must match", text="stderr")
        want("no folder", cli("--purpose", "x"), 2, "a folder is required", text="stderr")
        want("a version of a folder beside it", cli(str(base / "cli.2"), "--purpose", "x"), 2, "is a version of", text="stderr")
        want("--update on an unseeded folder", cli(str(base / "empty-one"), "--update"), 2, "has no .claude/", text="stderr")
        want("--update", cli(str(cl), "--update"), 0, "UPDATED " + str(cl), "ALL CHECKS PASS")
        guard = cl / ".claude" / "guard.py"
        guard.write_text(guard.read_text(encoding="utf-8") + "\n# edited\n", encoding="utf-8")
        want("--update over an edited guard", cli(str(cl), "--update"), 2, "has been edited", text="stderr")
        want("--update --force", cli(str(cl), "--update", "--force"), 0, "UPDATED ")
        want("--add", cli(str(cl), "--add", "second-pkg", "--purpose", "the second"), 0, "added ", "ALL CHECKS PASS")
        if not (cl / "src" / "second_pkg").is_dir():
            problems.append("--add did not make src/second_pkg")
        want("--add of a package it has", cli(str(cl), "--add", "second_pkg", "--purpose", "again"), 2, "would be a second", text="stderr")
        want("--add with no purpose", cli(str(cl), "--add", "third"), 2, "--purpose is required", text="stderr")
        want("--add with a bad name", cli(str(cl), "--add", "9x", "--purpose", "x"), 2, "must match", text="stderr")
        want("--add on an unseeded folder", cli(str(base / "empty-one"), "--add", "z", "--purpose", "x"), 2, "is not a seeded repo", text="stderr")
        doc = cli(str(cl), "--doctor")
        if doc.returncode not in (0, 1) or "Traceback" in doc.stderr:
            problems.append(f"--doctor crashed: {doc.returncode} {doc.stderr[-120:]!r}")

        print("\nseeded " + str(len(made)) + " files")
        print("refusals checked: " + str(len(must_refuse)) + "   allowances checked: "
              + str(len(must_allow)) + "   sweep checked: 3   rule guard checked: 6")
    finally:
        shutil.rmtree(base, ignore_errors=True)
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("SELFTEST " + ("FAILED: " + str(len(problems)) + " problem(s)" if problems else "OK"))
    return 1 if problems else 0


# ---------------------------------------------------------------------------- main


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="seed", description="Start a repo that needs nothing afterwards.")
    parser.add_argument("folder", nargs="?", type=Path)
    parser.add_argument("--purpose", default="", help="one sentence: what this is")
    parser.add_argument("--name", default="", help="python package name; default the folder's")
    parser.add_argument("--update", action="store_true",
                        help="refresh the guard, the settings and tools/check.py only")
    parser.add_argument("--remote", default="", help="set origin to this URL; never pushes")
    parser.add_argument("--doctor", action="store_true",
                        help="read-only: report on any repo, seeded or not")
    parser.add_argument("--force", action="store_true",
                        help="with --update, overwrite a guard that has been edited")
    parser.add_argument("--add", default="", metavar="PACKAGE",
                        help="put a second package into a repo that is already seeded (with --purpose)")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()

    if args.selftest:
        return selftest()
    if args.folder is None:
        parser.error("a folder is required (or --selftest)")
    folder = args.folder.resolve()

    if args.doctor:
        return doctor(folder)

    if args.update:
        if not (folder / ".claude").is_dir():
            parser.error(str(folder) + " has no .claude/ - seed it first")
        guard = folder / ".claude" / "guard.py"
        stamp = folder / ".claude" / "guard.sha256"
        if guard.is_file() and stamp.is_file() and not args.force:
            import hashlib

            if hashlib.sha256(guard.read_bytes()).hexdigest() != stamp.read_text(
                    encoding="utf-8").strip():
                parser.error("the guard has been edited since it was stamped. Overwriting it "
                             "would throw that away - pass --force if that is what you want.")
        install_guard(folder)
        print("UPDATED " + str(folder) + "  (guard, settings, tools/check.py)")
        return check(folder)

    if args.add:
        package = args.add.lower().replace("-", "_").replace(".", "_")
        gate = folder / "tools" / "check.py"
        if not (folder / ".claude" / "guard.py").is_file() or not gate.is_file():
            parser.error(str(folder) + " is not a seeded repo. --add puts a second package into one.")
        if not NAME_OK.match(package):
            parser.error("package name " + package + " must match [a-z][a-z0-9_]*")
        if not args.purpose.strip():
            parser.error("--purpose is required: one sentence saying what " + package + " is")
        have = sorted(p.name for p in (folder / "src").iterdir() if p.is_dir()) if (folder / "src").is_dir() else []
        dupes = sibling("dupes_guard", "guards/dupes/dupes.graph")
        twin = package if package in have else (dupes.version_of(package, set(have))
                                                or next(iter(dupes.reordered(package, [h for h in have if dupes.words(h) == dupes.words(package)])), ""))
        if twin:
            parser.error("src/" + package + " would be a second " + twin + ", which this repo already has. Extend src/"
                         + twin + ". A deliberate twin is "
                         + sibling("settings_merge", ".").owner() + "'s decision.")
        if "for script in scripts" not in gate.read_text(encoding="utf-8"):
            parser.error("this repo's tools/check.py runs one test script only. Run --update first, then --add.")
        made = add_package(folder, package, args.purpose.strip())
        print("added " + ", ".join(made) + "\nname it in README.md's layout table, so the next session finds it")
        return check(folder)

    if folder.exists() and any(folder.iterdir()):
        parser.error(str(folder) + " is not empty. --update refreshes an existing repo. --add puts a second package in.")
    dupes = sibling("dupes_guard", "guards/dupes/dupes.graph")
    twin = dupes.twin_workspace(folder)
    if twin:
        parser.error(folder.name + " is a version of " + twin + ", which is already beside it. Work in " + twin
                     + ". A rebuild is " + sibling("settings_merge", ".").owner()
                     + "'s decision: they add `" + folder.name + "` to " + str(dupes.MACHINE_ALLOWED) + ".")
    if not args.purpose.strip():
        parser.error("--purpose is required: one sentence saying what this is")
    package = (args.name or folder.name).lower().replace("-", "_").replace(".", "_")
    if not NAME_OK.match(package):
        parser.error("package name " + package + " must match [a-z][a-z0-9_]*; pass --name")

    folder.mkdir(parents=True, exist_ok=True)
    made = seed(folder, args.purpose.strip(), package)
    if args.remote:
        subprocess.run(["git", "remote", "add", "origin", args.remote], cwd=folder, check=False)
    print("seeded " + str(len(made)) + " files in " + str(folder))
    code = check(folder)
    print("\nSEEDED " + str(folder) + "  (nothing committed, nothing pushed)")
    print("first read: README.md, then docs/60-plans/ACTIVE.md")
    return code


if __name__ == "__main__":
    sys.exit(main())
