"""surfaceGHM: the cutbox test. GithubMaster is judged by what `ghm` prints, not by what is inside it.

Each case in surface/cases.txt is one `ghm` command. All cases run in order in one throwaway sandbox (its own HOME,
GHM_DATA, a PATH with only python and git, and a git workspace), and each must print exactly what its saved snapshot surface/<name>.txt says, exit code
included. ` <<< <line>` after the arguments gives the command that line on stdin. Paths and times are written as {ghm}, {sandbox}, {ws}, {new}, {python}, {time}, so a snapshot is the same on every PC.
The inside of GithubMaster may be rewritten freely: while every snapshot still matches, the surface holds.
The promises the snapshots pin down are written for people in CONTRACT.md at the repo root.

    python -B workshop/bench/surfaceGHM.py                  check every case; exit 1 and a short diff on a change
    python -B workshop/bench/surfaceGHM.py update [<name>]  rerun and keep the new output (a deliberate change only)
    python -B workshop/bench/surfaceGHM.py --selftest

Snapshots use golden.snap's format (loadout/kits/test/golden/golden.snap): a first line `# command: ghm ...`, then
stdout and stderr, then `[exit N]`.
"""

from __future__ import annotations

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
GHM = HERE.parents[1]
sys.path[:0] = [str(GHM / "loadout" / "kits"), str(GHM / "loadout" / "kits" / "test" / "golden" / "golden.snap")]
import hookkit as kit  # noqa: E402
sys.path.insert(0, str(GHM / "loadout"))
import contractdiffGHM  # noqa: E402
import warmrun  # noqa: E402
from golden_snap import HEAD, SHOWN  # noqa: E402

FOLDER = HERE / "surface"
CASES = FOLDER / "cases.txt"
DOOR = GHM / "loadout" / "ghmGHM.py"


def cases(path: Path = CASES) -> list:
    """(name, arguments) for each line `<name> | <arguments>`, in file order."""
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            name, _, rest = line.partition("|")
            out.append((name.strip(), rest.strip()))
    return out


def sandbox() -> dict:
    """A fresh folder with its own home, data and one git workspace, and the environment that points ghm at them."""
    top = Path(tempfile.mkdtemp(prefix="surface-"))
    ws = top / "ws"
    ws.mkdir()
    kit.git(ws, "init", "-q")
    home = top / "home"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "GHM_", "XDG_"))}
    env.update(HOME=str(home), USERPROFILE=str(home), APPDATA=str(home / "AppData" / "Roaming"),
               LOCALAPPDATA=str(home / "AppData" / "Local"), XDG_CONFIG_HOME=str(home / ".config"),
               XDG_DATA_HOME=str(home / ".local" / "share"), XDG_CACHE_HOME=str(home / ".cache"),
               GHM_DATA=str(top / "data"), GHM_HOME=str(GHM), PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", PATH=bare(top / "bin"))
    home.mkdir()
    return {"top": top, "ws": ws, "new": top / "new", "env": env}


def bare(folder: Path) -> str:
    """A PATH with only python and git, as on a fresh CI runner: a case must not pass because this PC happens to
    have rtk or graphify (CI 2026-12-05: `lean` needs rtk, and its snapshots held here and failed there). Windows
    gets their folders instead of links (git for Windows' own folder carries the bash its hooks need)."""
    git = shutil.which("git") or "git"
    if os.name == "nt":
        return os.pathsep.join(dict.fromkeys([str(Path(sys.executable).parent), str(Path(git).parent)]))
    folder.mkdir()
    for name, target in (("git", git), ("python", sys.executable), ("python3", sys.executable)):
        (folder / name).symlink_to(target)
    for name in ("sh", "bash"):                 # hook commands and installers run through a shell
        if shutil.which(name):
            (folder / name).symlink_to(shutil.which(name))
    return str(folder)


def plain(text: str, box: dict) -> str:
    """Machine paths and clock times turned into placeholders, so the snapshot is the same on any PC, any day."""
    swaps = [(box["ws"], "{ws}"), (box["new"], "{new}"), (box["top"], "{sandbox}"), (GHM, "{ghm}"),
             (Path(sys.executable), "{python}")]
    for path, mark in swaps:
        forms = {str(path), str(path.resolve()), path.as_posix(), path.resolve().as_posix()}
        for form in sorted(forms | {f.replace("\\", "\\\\") for f in forms}, key=len, reverse=True):
            text = text.replace(form, mark)          # also JSON's escaped form of a Windows path
    text = re.sub(r"(?<!\d)(?:\d{4}-\d{2}-\d{2}[-T ]?\d{2}:?\d{2}:?\d{2}|\d{8}[-T]\d{6})(?!\d)", "{time}", text)
    # the rest of a path after its placeholder is written with / (CI 2026-12-05, Windows: {sandbox}\data\backups)
    text = re.sub(r"(\{(?:ws|new|sandbox|ghm|python)\})([^\s\"'`]*)",
                  lambda m: m[1] + m[2].replace("\\\\", "/").replace("\\", "/"), text)
    return text.replace("\r\n", "\n")


def snapshot(folder: Path, name: str, system: str = os.name) -> Path:
    """The saved output of a case: <name>.windows.txt on Windows when there is one, else <name>.txt. Only for output
    that differs by design (2026-12-05: the layout guard adds a drive-letter case on Windows, so its corpus is 37,
    not 36); never to hide a difference nobody chose."""
    own = folder / f"{name}.windows.txt"
    return own if system == "nt" and own.exists() else folder / f"{name}.txt"


def run(args: str, box: dict, door: Path = DOOR) -> str:
    line, fed, given = args.partition(" <<< ")           # after <<<: the one line the command reads on stdin (`mcp`)
    words = [w.format(ws=box["ws"], new=box["new"]) for w in shlex.split(line)]   # split first: Windows backslashes
    try:
        # forked from one warm interpreter (loadout/warmrun.py): ~60 ms of start less a case, same output and exit code
        done = box["run"].run([sys.executable, "-B", str(door)] + words, cwd=str(box["ws"]), env=box["env"],
                              capture=True, timeout=300, stdin_null=not fed, input=given + "\n" if fed else None)
        said, code = done.stdout + done.stderr, done.returncode
    except (subprocess.SubprocessError, OSError) as why:
        said, code = f"[could not run: {why}]\n", "none"
    said = said if said.endswith("\n") or not said else said + "\n"
    return f"{HEAD}ghm {args}\n" + plain(said, box) + f"[exit {code}]\n"


def sweep(folder: Path = FOLDER, keep: tuple = (), door: Path = DOOR) -> list:
    """Run every case in order. Without `keep`, report each change; names in `keep` ('*' = all) are saved instead."""
    if not cases(folder / "cases.txt"):
        return [f"surface: no case in {(folder / 'cases.txt').name}, so nothing was held"]
    box, out = sandbox(), []
    box["run"] = warmrun.Runner(box["env"])
    try:
        for name, args in cases(folder / "cases.txt"):
            now, path = run(args, box, door), snapshot(folder, name)
            if "*" in keep or name in keep:
                path.write_text(now, encoding="utf-8", newline="\n")
                out += [f"saved {path.name}"]
                continue
            if not path.exists():
                out += [f"surface: {name} has no snapshot; `surfaceGHM.py update {name}` saves its output"]
                continue
            old = path.read_text(encoding="utf-8")
            if old != now:
                rows = list(difflib.unified_diff(old.splitlines(), now.splitlines(), "saved", "now", lineterm="", n=0))
                out += [f"surface: {name} changed (ghm {args}); `surfaceGHM.py update {name}` keeps the new output:"]
                out += ["  " + r for r in rows[:SHOWN]] + [f"  ... {len(rows) - SHOWN} more lines"] * (len(rows) > SHOWN)
    finally:
        box["run"].close()
        shutil.rmtree(box["top"], ignore_errors=True)
    return out


def selftest() -> int:
    """A fake door whose output depends on a file: unchanged passes, changed is caught, update accepts, paths hidden."""
    tmp = Path(tempfile.mkdtemp(prefix="surface-test-"))
    door, said = tmp / "door.py", tmp / "said.txt"
    door.write_text("import sys, os\nprint(open(%r).read().strip(), os.getcwd())\nsys.stdout.write(sys.stdin.read())\nsys.exit(len(sys.argv) - 1)\n"
                    % str(said), encoding="utf-8")
    (tmp / "cases.txt").write_text("# a comment\none | where\ntwo | at {ws} x\n", encoding="utf-8")
    said.write_text("a", encoding="utf-8")
    missing = "\n".join(sweep(tmp, door=door))
    bad = ["missing snapshot not reported"] * ("one has no snapshot" not in missing)
    first = [s for s in sweep(tmp, keep=("*",), door=door) if not s.startswith("saved ")]
    bad += ["update did not save both"] * (sorted(p.name for p in tmp.glob("[ot]*.txt")) != ["one.txt", "two.txt"])
    snap = (tmp / "two.txt").read_text(encoding="utf-8") if (tmp / "two.txt").exists() else ""
    bad += [f"snapshot not plain: {snap!r}"] * (snap != f"{HEAD}ghm at {{ws}} x\na {{ws}}\n[exit 3]\n")
    bad += [f"first run said {first}"] * bool(first)
    bad += ["unchanged reported"] * bool(sweep(tmp, door=door))
    said.write_text("b", encoding="utf-8")
    seen = "\n".join(sweep(tmp, door=door))
    bad += ["change not caught"] * ("one changed" not in seen or "two changed" not in seen or "+b " not in seen)
    sweep(tmp, keep=("one",), door=door)
    seen = "\n".join(sweep(tmp, door=door))
    bad += ["update did not accept"] * ("one changed" in seen or "two changed" not in seen)
    (tmp / "cases.txt").write_text("fed | in <<< {a line}\n", encoding="utf-8")
    sweep(tmp, keep=("*",), door=door)
    snap = (tmp / "fed.txt").read_text(encoding="utf-8") if (tmp / "fed.txt").exists() else ""
    bad += [f"stdin not given: {snap!r}"] * (not snap.endswith("\n{a line}\n[exit 1]\n"))
    (tmp / "cases.txt").write_text("# a comment\none | where\ntwo | at {ws} x\n", encoding="utf-8")
    box = {"ws": tmp / "ws", "new": tmp / "new", "top": tmp}
    said = plain(f'saved in {tmp}\\data\\x.zip and "{tmp}\\\\b" ok\\no', box)
    bad += [f"windows path not written with /: {said!r}"] * (said != 'saved in {sandbox}/data/x.zip and "{sandbox}/b" ok\\no')
    size = plain("size 12345678901234 bytes at 2026-12-05 10:11:12", box)
    bad += [f"a plain number hidden as a time: {size!r}"] * (size != "size 12345678901234 bytes at {time}")
    (tmp / "cases.txt").write_text("# nothing\n", encoding="utf-8")
    bad += ["a list with no case passes"] * (not sweep(tmp, door=door))
    (tmp / "one.windows.txt").write_text("w", encoding="utf-8")
    bad += ["windows snapshot not used on windows"] * (snapshot(tmp, "one", "nt").name != "one.windows.txt")
    bad += ["windows snapshot used elsewhere"] * (snapshot(tmp, "one", "posix").name != "one.txt")
    bad += ["missing windows snapshot not falling back"] * (snapshot(tmp, "two", "nt").name != "two.txt")
    shutil.rmtree(tmp, ignore_errors=True)
    return kit.report("SURFACE", bad)


def main(args: list) -> int:
    if args[:1] == ["--selftest"]:
        return selftest()
    if args[:1] == ["update"]:
        known = {name for name, _ in cases()}
        wrong = [n for n in args[1:] if n not in known]
        if wrong:
            print(f"REFUSED: no case named {', '.join(wrong)}; the names are in {CASES.relative_to(GHM).as_posix()}")
            return 1
        said = sweep(keep=tuple(args[1:]) or ("*",))
        print("\n".join(said))
        return 1 if [s for s in said if not s.startswith("saved ")] else 0
    if args:
        print(__doc__)
        return 2
    said = sweep() + [f"contract: {fault}" for fault in contractdiffGHM.here()[0]]
    print("\n".join(said) if said else f"SURFACE HOLDS: {len(cases())} ghm commands print what they promised")
    return 1 if [s for s in said if not s.startswith("saved ")] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
