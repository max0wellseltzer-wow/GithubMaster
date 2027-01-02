"""gate.recipe: run goose headless until the repo's own checks pass, with the check files sealed.

    python gate_recipe.py write "<task>" [--open PATH ...] [--tries N]     writes .ghm/gate.recipe.json
    python gate_recipe.py run "<task>"   [--open PATH ...] [--tries N]     writes it, then `goose run --recipe` on it
    python gate_recipe.py --selftest

goose's recipes can retry a task until success checks exit 0, and fail the run after max_retries; someone has to write
those checks. This writes them from config/checks.txt. First among them is a seal: a sha256 of config/checks.txt and of
every file a check line names (a named folder: the files in it now), so rewriting the checker, emptying the list or
weakening a named test fails the run. goose holds the recipe in memory from the start, so editing the recipe file or
the list during the run changes nothing. --open PATH leaves a file the task has to change out of the seal.

Not covered: a file no check line names (a conftest.py added beside the tests, a module the checker imports). The
agent is told what is sealed, not why a check failed: goose resets the conversation on a retry, so the prompt asks it to
run the checks itself. GOOSE_MODE is left as the owner set it. Sibling: run.fixtests does one headless Claude Code run over failing tests.
 Idea of the retry loop: goose (Apache-2.0).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

CHECKS = "config/checks.txt"
RECIPE = ".ghm/gate.recipe.json"
PY = "python" if os.name == "nt" else "python3"
MANY, CHUNK = 400, 40           # files in one seal, and in one command (cmd.exe takes 8,191 characters)
SKIP = {".git", "__pycache__", ".ghm", "node_modules", ".venv", "target"}


def lines(repo: Path) -> list:
    path = repo / CHECKS
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    return [s.strip() for s in text.splitlines() if s.strip() and not s.strip().startswith("#")]


def named(repo: Path, commands: list) -> list:
    """The repo's files the check lines name, as paths from the root; the list itself first."""
    repo, found = repo.resolve(), [CHECKS]
    for command in commands:
        for word in shlex.split(command.replace("\\", "/"), comments=True):
            word = word.split("=")[-1].split("::")[0]
            for name in (word, word + ".py"):
                path = (repo / name).resolve()
                if not word or path == repo or repo not in path.parents:
                    continue
                for file in sorted(path.rglob("*")) if path.is_dir() else [path]:
                    rel = file.relative_to(repo)
                    if file.is_file() and not SKIP & set(rel.parts) and rel.suffix != ".pyc":
                        found.append(rel.as_posix())
    return list(dict.fromkeys(found))


def seal(repo: Path, files: list) -> list:
    """Commands that exit 0 only while every file holds the bytes it holds now. A missing file fails them too."""
    if len(files) > MANY:
        raise SystemExit(f"REFUSED: the checks name {len(files)} files, over {MANY}; name narrower paths or --open some")
    odd = [f for f in files if set(f) & set("\"'$`%!\n")]
    if odd:
        raise SystemExit(f"REFUSED: a sealed path holds a character a shell would read: {odd[0]!r}")
    pairs = [(f, hashlib.sha256((repo / f).read_bytes()).hexdigest()) for f in files]
    return [f'{PY} -B -c "import hashlib,sys;sys.exit(any(hashlib.sha256(open(p,\'rb\').read()).hexdigest()!=h for p,h in {pairs[i:i + CHUNK]}))"'
            for i in range(0, len(pairs), CHUNK)]


def recipe(repo: Path, task: str, opened: list = (), tries: int = 3) -> dict:
    commands = lines(repo)
    if not commands:
        raise SystemExit(f"REFUSED: {CHECKS} lists no check, so every run would pass")
    if any(mark in text for text in (task, *commands) for mark in ("{{", "{%", "{#")):
        raise SystemExit("REFUSED: goose reads {{ {% and {# as a template; the task or a check holds one")
    if tries < 1:
        raise SystemExit("REFUSED: --tries must be at least 1")
    free = {Path(p).as_posix() for p in opened}
    files = [f for f in named(repo, commands) if f not in free and not any(f.startswith(p + "/") for p in free)]
    prompt = (f"{task}\n\nThis run is accepted only when each command below exits 0, run from the repo root. Run them yourself, "
              "before you start and again before you finish:\n" + "\n".join(f"  {c}" for c in commands)
              + ("\nDo not change these files; a changed one fails the run: " + ", ".join(files) if files else ""))
    checks = [{"type": "shell", "command": c} for c in (seal(repo, files) if files else []) + commands]
    return {"version": "1.0.0", "title": "GHM gate", "description": "Retry until the repo's checks pass", "prompt": prompt,
            "retry": {"max_retries": tries, "timeout_seconds": 900, "checks": checks}}


def write(repo: Path, task: str, opened: list = (), tries: int = 3) -> Path:
    made = recipe(repo, task, opened, tries)
    path = repo / RECIPE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(made, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def selftest() -> int:
    import tempfile
    bad = []

    def accepted(repo: Path, made: dict) -> bool:          # goose: every check exits 0 in the shell, in order
        return all(subprocess.run(c["command"], shell=True, cwd=repo, capture_output=True).returncode == 0 for c in made["retry"]["checks"])

    def refused(*args) -> bool:
        try:
            recipe(*args)
        except SystemExit as stop:
            return str(stop).startswith("REFUSED")
        return False

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        bad += ["a repo with no checks got a recipe"] * (not refused(repo, "x"))
        (repo / "config").mkdir()
        (repo / "tests").mkdir()
        (repo / "tests/test_a.py").write_text("ok = 1\n", encoding="utf-8")
        check = "import sys\nsys.exit(open('work.txt').read().strip() != 'done')\n"
        (repo / "check.py").write_text(check, encoding="utf-8")
        (repo / CHECKS).write_text(f"# why\n{PY} -B check.py tests\n", encoding="utf-8")
        (repo / "work.txt").write_text("todo\n", encoding="utf-8")
        made = json.loads(write(repo, "finish the work").read_text(encoding="utf-8"))
        bad += ["unfinished work was accepted"] * accepted(repo, made)
        (repo / "work.txt").write_text("done\n", encoding="utf-8")
        bad += ["finished work was refused"] * (not accepted(repo, made))
        (repo / "tests/test_new.py").write_text("ok = 2\n", encoding="utf-8")
        bad += ["a new test was refused"] * (not accepted(repo, made))
        for name, text in (("check.py", "import sys\n"), (CHECKS, "# nothing\n"), ("tests/test_a.py", "")):
            kept = (repo / name).read_bytes()
            (repo / name).write_text(text, encoding="utf-8")
            bad += [f"a changed {name} was accepted"] * accepted(repo, made)
            (repo / name).write_bytes(kept)
        (repo / "tests/test_a.py").unlink()
        bad += ["a deleted test was accepted"] * accepted(repo, made)
        (repo / "tests/test_a.py").write_text("ok = 3\n", encoding="utf-8", newline="\n")
        bad += ["--open did not open the file"] * (not accepted(repo, recipe(repo, "x", ["tests/test_a.py"])))
        bad += ["a template mark went into a recipe"] * (not refused(repo, "use {{ x }}"))
        bad += ["the prompt does not name the check"] * ("check.py tests" not in made["prompt"])
    print("\n".join(bad) or "gate.recipe OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    asked = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    asked.add_argument("verb", choices=("write", "run"))
    asked.add_argument("task")
    asked.add_argument("--open", action="append", default=[], metavar="PATH")
    asked.add_argument("--tries", type=int, default=3)
    args = asked.parse_args(argv)
    repo = Path.cwd()
    goose = shutil.which("goose")
    if args.verb == "run" and not goose:
        raise SystemExit("REFUSED: goose is not on PATH; `write` makes the recipe for another computer")
    path = write(repo, args.task, args.open, args.tries)
    if args.verb == "write":
        print(f"wrote {path}\ngoose run --no-session --recipe {RECIPE} --max-turns 30")
        return 0
    return subprocess.run([goose, "run", "--no-session", "--recipe", str(path), "--max-turns", "30"], cwd=repo).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
