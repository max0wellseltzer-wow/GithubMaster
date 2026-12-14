"""Every command the subject's .md files tell a reader to run, checked by docs.commands. `docs: <glob>` (default `**/*.md`)

The glob is git's (`**` any folders); there are no braces, so want `in [1-9]` when 0 files would be a mistake.
More globs are separated by spaces, and one that starts with `!` takes files out (`docs: a/**/*.md !a/out/**`).

    repo:https://github.com/o/r | docs: | has ^0 problems | every `python x.py` its docs name exists

docs.commands is GithubMaster's PostToolUse hook that checks one .md as it is written; this runs its problems() on
every committed .md of any repo at once (scripts named with `python`/`sh` exist, `/plugin` lines are real forms). Sees
`problems` (a number), `files` (how many .md were read) and `out`: the count line, then one line per problem.
"""
from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

CHECK = Path(__file__).resolve().parents[3] / "loadout" / "checks" / "docs" / "docs.commands" / "docs_commands.py"


def run(subject: Path, text: str) -> dict:
    loaded = importlib.util.spec_from_file_location("docs_commands_for_lab", CHECK)
    check = importlib.util.module_from_spec(loaded)
    loaded.loader.exec_module(check)
    globs = text.split() or ["**/*.md"]
    keep = [g for g in globs if not g.startswith("!")] or ["**/*.md"]
    drop = [g[1:] for g in globs if g.startswith("!")]
    specs = [f":(glob){g}" for g in keep] + [f":(exclude,glob){g}" for g in drop]
    listed = subprocess.run(["git", "ls-files", "-z", "--", *specs], cwd=subject, capture_output=True, text=True)
    names = listed.stdout.split("\0") if listed.returncode == 0 else sorted(
        {p.relative_to(subject).as_posix() for g in keep for p in subject.glob(g) if ".git" not in p.parts}
        - {p.relative_to(subject).as_posix() for g in drop for p in subject.glob(g)})
    files = sorted(subject / n for n in names if n and (subject / n).is_file())
    found = [f"{md.relative_to(subject).as_posix()} {p}" for md in files for p in check.problems(md, subject)]
    out = "\n".join([f"{len(found)} problems in {len(files)} .md files", *found])
    return {"problems": len(found), "files": len(files), "out": out, "exit": 0 if not found else 1}
