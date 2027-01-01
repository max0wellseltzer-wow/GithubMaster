"""surface.py: Assay is judged by what its commands print, not by what is inside them.

The promises are written for people in CONTRACT.md at the repo root. Each row there with a case is one line of
surface/cases.txt. All cases run in order in one throwaway sandbox: a small git repo built here with fixed authors and
dates (so every commit hash is the same on every PC), its own HOME, and Assay's results in the repo's own `.assay/`.
Each must print exactly what its saved snapshot surface/<case>.txt says, exit code included. Machine paths, clock
times and durations are written as {repo}, {sandbox}, {assay}, {python}, {time}, {today}, {secs}.
The inside of Assay may be rewritten freely: while every snapshot still matches, the surface holds.

    python -I -B assay/surface.py run               check every case; a short diff per change; ends SURFACE HOLDS or SURFACE BROKE: N
    python -I -B assay/surface.py update [<case>]   rerun and keep the new output (a deliberate change only)

cases.txt: `<case> | <script> <args> [< <stdin file>]` runs a script of assay/ in the sandbox repo;
`@ write <path> <text>` changes a file between cases (\\n in text is a newline; a relative path is in the repo).
Never touches this repo: the sandbox is a temp folder, removed at the end. Standard library only.
"""

from __future__ import annotations

import datetime
import difflib
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FOLDER = HERE / "surface"
CASES = FOLDER / "cases.txt"
HEAD = "# command: "
SHOWN = 30


def lines(path: Path = CASES) -> list:
    """('case', name, args) and ('write', path, text) in file order."""
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("@ write "):
            where, _, text = line[len("@ write "):].partition(" ")
            out.append(("write", where, text.replace("\\n", "\n")))
        else:
            name, _, rest = line.partition("|")
            out.append(("case", name.strip(), rest.strip()))
    return out


def names(path: Path = CASES) -> list:
    return [n for kind, n, _ in lines(path) if kind == "case"]


def git(repo: Path, env: dict, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(repo), env=env, check=True, capture_output=True)


def sandbox() -> dict:
    """A temp folder with a home, input files, and a git repo of five dated commits to a record table and a note."""
    top = Path(tempfile.mkdtemp(prefix="assay-surface-"))
    home, repo, inp = top / "home", top / "repo", top / "in"
    for d in (home, repo, inp):
        d.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ASSAY_", "GIT_", "CLAUDE", "PYTHON"))}
    env.update(HOME=str(home), USERPROFILE=str(home), XDG_CONFIG_HOME=str(home / ".config"), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="surface", GIT_AUTHOR_EMAIL="surface@example.invalid", GIT_COMMITTER_NAME="surface",
               GIT_COMMITTER_EMAIL="surface@example.invalid", TZ="UTC", LC_ALL="C", COLUMNS="100",
               PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    git(repo, env, "init", "-q")
    git(repo, env, "symbolic-ref", "HEAD", "refs/heads/main")
    for i in range(1, 6):
        rows = "".join(f"{j},x{j}\n" for j in range(1, i + 1))
        (repo / "r.csv").write_text("id,v\n" + rows, encoding="utf-8", newline="\n")
        (repo / "notes.md").write_text("# notes\n" + "".join(f"line {j}\n" for j in range(1, i + 1)), encoding="utf-8", newline="\n")
        git(repo, env, "add", "r.csv", "notes.md")
        stamp = f"2026-01-0{i}T10:00:00+00:00"
        git(repo, dict(env, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp), "commit", "-q", "-m", f"add row {i}")
    for i in range(1, 5):   # four versions of a log that only grows, then one that rewrote it
        (inp / f"v{i}.csv").write_text("id,v\n" + "".join(f"{j},x{j}\n" for j in range(1, i + 1)), encoding="utf-8", newline="\n")
    for name, event in (("start", '"SessionStart"'), ("pre", '"PreToolUse", "tool_name": "Edit"'), ("post", '"PostToolUse", "tool_name": "Edit"')):
        tool = ', "tool_input": {"file_path": "%s"}' % (repo / "r.csv").as_posix() if name != "start" else ""
        (inp / f"{name}.json").write_text('{"hook_event_name": %s, "cwd": "%s"%s}' % (event, repo.as_posix(), tool), encoding="utf-8")
    (inp / "bad.csv").write_text("id,v\n1,x1\n1,dup\n", encoding="utf-8", newline="\n")
    return {"top": top, "repo": repo, "env": env}


def plain(text: str, box: dict) -> str:
    """Machine paths, clock times and durations turned into placeholders, so a snapshot is the same anywhere, any day."""
    swaps = [(box["repo"], "{repo}"), (box["top"], "{sandbox}"), (ROOT, "{assay}"), (Path(sys.executable), "{python}")]
    for path, mark in swaps:
        forms = {str(path), str(path.resolve()), path.as_posix(), path.resolve().as_posix()}
        for form in sorted(forms | {f.replace("\\", "\\\\") for f in forms}, key=len, reverse=True):
            text = text.replace(form, mark)
    text = re.sub(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(\.\d+)?([+-]\d{2}:?\d{2}|Z)?", "{time}", text)
    for day in {datetime.date.today().isoformat(), datetime.datetime.now(datetime.timezone.utc).date().isoformat()}:
        text = text.replace(day, "{today}")
    text = re.sub(r"(?<![\w.{])\d+(?:\.\d+)?s\b", "{secs}", text)
    text = re.sub(r"(\{(?:repo|sandbox|assay|python)\})([^\s\"'`]*)", lambda m: m[1] + m[2].replace("\\\\", "/").replace("\\", "/"), text)
    return text.replace("\r\n", "\n")


def fill(text: str, box: dict) -> str:
    return text.replace("{repo}", str(box["repo"])).replace("{sandbox}", str(box["top"]))


def run(args: str, box: dict) -> str:
    words = [fill(w, box) for w in shlex.split(args)]
    feed = None
    if "<" in words:
        at = words.index("<")
        feed, words = Path(words[at + 1]).read_bytes(), words[:at]
    try:
        done = subprocess.run([sys.executable, "-I", "-B", str(HERE / words[0])] + words[1:], cwd=str(box["repo"]),
                              env=box["env"], input=feed, stdin=None if feed is not None else subprocess.DEVNULL,
                              capture_output=True, timeout=300)
        said = done.stdout.decode("utf-8", "replace") + done.stderr.decode("utf-8", "replace")
        code = done.returncode
    except (subprocess.SubprocessError, OSError) as why:
        said, code = f"[could not run: {why}]\n", "none"
    said = said if said.endswith("\n") or not said else said + "\n"
    return f"{HEAD}{args}\n" + plain(said, box) + f"[exit {code}]\n"


def sweep(keep: tuple = ()) -> tuple:
    """Run every line in order. Returns (changes, saved). Names in `keep` ('*' = all) are saved, not compared."""
    box, out, saved = sandbox(), [], []
    try:
        for kind, name, rest in lines():
            if kind == "write":
                path = Path(fill(name, box))
                path = path if path.is_absolute() else box["repo"] / path
                path.write_text(fill(rest, box), encoding="utf-8", newline="\n")
                continue
            now, path = run(rest, box), FOLDER / f"{name}.txt"
            if "*" in keep or name in keep:
                path.write_text(now, encoding="utf-8", newline="\n")
                saved.append(f"saved {path.name}")
                continue
            if not path.exists():
                out.append(f"surface: {name} has no snapshot; `surface.py update {name}` saves its output")
                continue
            old = path.read_text(encoding="utf-8")
            if old != now:
                rows = list(difflib.unified_diff(old.splitlines(), now.splitlines(), "saved", "now", lineterm="", n=0))
                out.append(f"surface: {name} changed ({rest}); `surface.py update {name}` keeps the new output:")
                out += ["  " + r for r in rows[:SHOWN]] + [f"  ... {len(rows) - SHOWN} more lines"] * (len(rows) > SHOWN)
    finally:
        shutil.rmtree(box["top"], ignore_errors=True)
    return out, saved


def main(args: list) -> int:
    if args[:1] == ["update"]:
        wrong = [n for n in args[1:] if n not in names()]
        if wrong:
            print(f"REFUSED: no case named {', '.join(wrong)}; the names are in assay/surface/cases.txt")
            return 1
        out, saved = sweep(keep=tuple(args[1:]) or ("*",))
        print("\n".join(saved + out))
        return 1 if out else 0
    if args in ([], ["run"]):
        out, _ = sweep()
        broke = sum(1 for line in out if line.startswith("surface: "))
        print("\n".join(out + [f"SURFACE BROKE: {broke}" if broke else f"SURFACE HOLDS: {len(names())} assay commands print what they promised"]))
        return 1 if broke else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
