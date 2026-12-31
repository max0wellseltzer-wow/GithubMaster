"""scarsGHM: what broke, far away, when something here was touched. One line a scar, read by hooks, maps and the gate.

    python -B workshop/bench/scarsGHM.py                 every scar
    python -B workshop/bench/scarsGHM.py PATH            the scars of one file or piece, both ways: what it broke, what broke it
    python -B workshop/bench/scarsGHM.py --json          the same rows for a program: touched, broke, what, proof, how, hidden
    python -B workshop/bench/scarsGHM.py --stale         rows whose touched or broken file is gone
    python -B workshop/bench/scarsGHM.py --selftest

A row is one file in config/scars.d/ (rowsGHM: two branches that each add one never conflict):
    edit:<glob> | <what broke>: <how, in a few words> | <the proof: a command or a commit> | <cut, gate or blackout> <date>
`edit:` is a hidden link: the broken side names the touched side nowhere in its code, so no search from there finds it.
`link:` is an open one (it does name it): kept for the maps, and never said to a session.

Nobody has to remember any of this:
    before an edit   the capsule.cue hook, which every tool call here ran already, says a file's hidden scars once a
                     session when Claude is about to WRITE it (Edit, Write, sed -i, mv, rm). A read says nothing
    after a repair   benchGHM --selftests (the gate) hands saw() its verdicts. A selftest that fails although nothing of its
                     own piece was changed is noted in the git folder with the work as it stood. When it passes again the
                     change is tried alone, piece by piece, in a throwaway clone; the one that breaks it alone is the
                     scar, and its row is written. None or two alike: no row, because a guess would be believed
    every week       blackoutGHM.py adds what it finds
Cost: no model, no tokens but the scar's own line, before the edit it is about. A green gate reads one small file.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import rowsGHM  # noqa: E402

LOG = "config/scars.txt"            # rowsGHM reads and writes config/scars.d/ for it
NOTED = "ghm-red.json"              # in the git folder: the reds whose cause lies elsewhere
UNITS, SECONDS, DAYS = 12, 120, 14  # an attribution tries at most so many pieces, so long; a red is forgotten after DAYS
NOISE = re.compile(r"^\s*$|^\s*(Traceback|File |\^+|raise |sys\.exit)|FAILED\W*$")


def git(repo, *args: str, **more) -> str:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", **more)
    return done.stdout.strip() if done.returncode == 0 else ""


def scars(repo=ROOT) -> list[dict]:
    """Every row that can be read, oldest first."""
    out = []
    for line in rowsGHM.lines(Path(repo) / LOG, errors="replace"):
        bits = [b.strip() for b in line.split(" | ")]
        kind, _, glob = bits[0].partition(":")
        if len(bits) != 4 or kind not in ("edit", "link") or not glob:
            continue
        broke, _, what = bits[1].partition(": ")
        how, _, day = bits[3].partition(" ")
        out.append({"touched": glob, "broke": broke, "what": what, "proof": bits[2], "how": how, "date": day, "hidden": kind == "edit"})
    return out


def unit(path: str) -> str:
    """What a path belongs to: its piece's folder (loadout/.../name.kind), else the file itself."""
    parts = path.split("/")
    for i, part in enumerate(parts[:-1]):
        if parts[0] == "loadout" and i > 1 and "." in part and not part.startswith("."):
            return "/".join(parts[:i + 1])
    return path


def last_part(touched: str) -> str:
    return touched.removesuffix("/*").rstrip("/").rsplit("/", 1)[-1]


def add(repo, touched: str, broke: str, what: str, proof: str, how: str, hidden: bool = True) -> Path | None:
    """Write a scar, unless this touched already broke this. `touched` is a path; a folder stands for all in it."""
    glob = touched + "/*" if (Path(repo) / touched).is_dir() else touched
    if any((s["touched"], s["broke"]) == (glob, broke) for s in scars(repo)):
        return None
    clean = lambda text, most: " ".join(str(text).replace("|", "/").split())[:most]  # noqa: E731
    row = " | ".join((f"{'edit' if hidden else 'link'}:{glob}", f"{clean(broke, 120)}: {clean(what, 170)}", clean(proof, 200),
                      f"{how} {time.strftime('%Y-%m-%d')}"))
    rowsGHM.folder(Path(repo) / LOG).mkdir(parents=True, exist_ok=True)
    return rowsGHM.append(Path(repo) / LOG, row)


def named(repo, broken: str, touched: str) -> bool:
    """Whether the broken side's code (its comments and docstrings apart) names the touched piece or one of its scripts."""
    import retireGHM
    broken = broken if broken.endswith(".py") else "workshop/bench/benchGHM.py"       # a check inside the bench
    top, home = Path(repo) / touched, Path(repo) / broken
    scripts = [p.stem for p in top.glob("*.py") if p.name != "install.py"] if top.is_dir() else [top.stem]
    # a script counts as `x.py` or as an import: its bare stem is often a plain word (memory, words, table)
    said = [re.escape(top.name)] + [rf"{re.escape(w)}\.py|(?:import|from)\s+{re.escape(w)}\b" for w in scripts]
    beside = home.parent.glob("*.py") if unit(broken) != broken else [home]
    code = "\n".join(retireGHM.idle_code(p, p.read_text(encoding="utf-8", errors="replace")) for p in beside if p.is_file())
    return re.search(rf"(?<![\w.])(?:{'|'.join(said)})(?!\w)", code) is not None


def last_words(text: str) -> str:
    """The line of a failed run that says why."""
    lines = [ln.strip(" -") for ln in text.splitlines() if not NOISE.search(ln)]
    return re.sub(r"(?:/private)?/tmp/[^/\s'\"]+", "", lines[-1] if lines else "it fails")[:170]


def selftest_script(repo, name: str) -> str:
    """A selftest's name in the gate's list -> its script, or the name itself when it is a check inside the bench."""
    for path in (name, f"loadout/{name}"):
        if name.endswith(".py") and (Path(repo) / path).is_file():
            return path
    hit = re.search(r"^workshop (\w+)$|\((\w+)\)$", name)
    for word in filter(None, hit.groups() if hit else ()):
        for folder in ("bench", "build"):
            if (Path(repo) / f"workshop/{folder}/{word}.py").is_file():
                return f"workshop/{folder}/{word}.py"
    return name


def command(script: str) -> str:
    return f"{script} --selftest" if script.endswith(".py") else f'workshop/bench/benchGHM.py --selftests --one "{script}"'


def clone(repo, to: Path, commit: str) -> Path:
    """A throwaway clone that shares the objects and nothing else: no remote, no hooks, nothing written back."""
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(repo), str(to)], check=True, capture_output=True)
    for args in (("remote", "remove", "origin"), ("config", "user.name", "ghm"), ("config", "user.email", "ghm@example.invalid"),
                 ("config", "core.hooksPath", os.devnull), ("config", "commit.gpgsign", "false"),
                 ("config", "core.autocrlf", "false"), ("config", "core.safecrlf", "false"), ("checkout", "-q", "--detach", commit)):
        subprocess.run(["git", "-C", str(to), *args], check=True, capture_output=True)
    return to


def passes(copy: Path, script: str, seconds: float = 120) -> tuple[bool, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR",) and not k.startswith("GIT_")}
    try:
        done = subprocess.run([sys.executable, "-B", *shlex.split(command(script))], cwd=copy, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=seconds)
    except subprocess.TimeoutExpired:
        return False, "it never ends"
    return done.returncode == 0, done.stdout + done.stderr


def where_it_left(repo) -> str:
    """Where this work left the main branch; the last commit when there is none to leave."""
    for main in ("origin/HEAD", "origin/master", "origin/main", "master", "main"):
        if got := git(repo, "merge-base", "HEAD", main):
            return got
    return git(repo, "rev-parse", "HEAD")


def snapshot(repo) -> str:
    """The work as it stands, new files too, as a tree in git's store. The index and the files are left alone."""
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        git(repo, "read-tree", "HEAD", env=env)
        git(repo, "add", "-A", env=env)
        return git(repo, "write-tree", env=env)


def changed(repo, base: str, tree: str) -> list[str]:
    return git(repo, "diff", "--name-only", "--no-renames", base, tree).splitlines()


def blame(repo, script: str, base: str, tree: str, until: float) -> tuple[str, str]:
    """(the one changed piece that breaks this selftest alone, its last words), ("", "") when none or more than one does."""
    units = [u for u in dict.fromkeys(unit(p) for p in changed(repo, base, tree)) if not u.startswith("config/scars.d/")]
    if len(units) > UNITS:
        return "", ""
    guilty = []
    with tempfile.TemporaryDirectory(prefix="ghm-scar-", ignore_cleanup_errors=True) as tmp:
        copy = clone(repo, Path(tmp) / "copy", base)
        if not passes(copy, script)[0]:
            return "", ""                                     # it was red before this work: not this work's scar
        for one in units:
            if time.monotonic() > until:
                return "", ""
            there = bool(git(repo, "ls-tree", tree, "--", one))
            git(copy, "rm", "-rqf", "--ignore-unmatch", "--", one)
            if there:
                git(copy, "checkout", tree, "--", one)
            ok, said = passes(copy, script)
            git(copy, "reset", "-q", "--hard", base)
            git(copy, "clean", "-fdq")
            if not ok:
                guilty.append((one, last_words(said)))
    return guilty[0] if len(guilty) == 1 else ("", "")


def saw(verdicts: list[tuple[str, bool]], repo=ROOT) -> list[str]:
    """The gate's verdicts, handed over at its end: notes a red whose cause lies elsewhere; writes the scar once it is green."""
    home = git(repo, "rev-parse", "--path-format=absolute", "--git-dir")
    if not home or os.environ.get("CI") or os.environ.get("GHM_NO_SCARS"):
        return []
    notes = Path(home) / NOTED
    try:
        red = {k: v for k, v in json.loads(notes.read_text(encoding="utf-8")).items() if time.time() - v["at"] < DAYS * 86400}
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        red = {}
    before, said, tree = dict(red), [], ""
    for name, ok in verdicts:
        if ok and name not in red:
            continue
        script = selftest_script(repo, name)
        if not ok and name not in red:
            tree = tree or snapshot(repo)
            base = where_it_left(repo)
            touched = {unit(p) for p in changed(repo, base, tree)} if tree and base else set()
            if touched and unit(script) not in touched:
                red[name] = {"at": time.time(), "base": base, "tree": tree}
        elif ok and name in red:
            note = red.pop(name)
            one, why = blame(repo, script, note["base"], note["tree"], time.monotonic() + SECONDS)
            if one:
                row = add(repo, one, script, why, f"python -B {command(script)}", "gate", not named(repo, script, one))
                if row:
                    said.append(f"scar kept: a change to {one} broke {script}. Commit {row.relative_to(repo).as_posix()} with the repair.")
    if red != before:
        notes.write_text(json.dumps(red), encoding="utf-8")
    return said


def stale(repo=ROOT) -> list[dict]:
    held = git(repo, "ls-files").splitlines()
    alive = lambda glob: any(fnmatch.fnmatch(p, glob) for p in held)  # noqa: E731
    return [s for s in scars(repo) if not alive(s["touched"]) or (s["broke"].endswith(".py") and s["broke"] not in held)]


def about(path: str, repo=ROOT) -> list[dict]:
    path = path.replace("\\", "/").strip("/")
    path = os.path.relpath(path, repo).replace("\\", "/") if os.path.isabs("/" + path) and path.startswith(str(repo).strip("/")) else path
    return [s for s in scars(repo) if fnmatch.fnmatch(path, s["touched"]) or path in (last_part(s["touched"]), s["touched"].removesuffix("/*"))
            or s["broke"] == path or unit(s["broke"]) == path or path == last_part(unit(s["broke"]))]


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        far, near, own = "loadout/kits/x/x.table/table.py", "loadout/kits/y/y.reader/reader.py", "loadout/kits/z/z.own/own.py"
        def put(rel, text):
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text, encoding="utf-8", newline="\n")
        reader = ("import sys\nfrom pathlib import Path\nhit = [p for p in Path(__file__).resolve().parents[2].rglob('*.py') if 'WORDS = 3' in p.read_text(encoding='utf-8') and p.name != Path(__file__).name]\n"
                  "print('reader OK' if hit else 'no words found'); sys.exit(not hit)\n")
        put(far, "WORDS = 3\n")
        put(near, reader)
        put(own, "import sys\nsys.exit(0)\n")
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        for args in (("config", "user.name", "t"), ("config", "user.email", "t@example.invalid"), ("config", "core.autocrlf", "false"), ("config", "core.safecrlf", "false"), ("config", "commit.gpgsign", "false"),
                     ("config", "core.hooksPath", os.devnull), ("add", "-A"), ("commit", "-qm", "start"), ("checkout", "-qb", "work")):
            subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
        held, name = {k: os.environ.pop(k) for k in ("CI", "GHM_NO_SCARS") if k in os.environ}, "kits/y/y.reader/reader.py"
        try:
            bad += ["spoke on a green gate"] * bool(saw([(name, True)], repo) or scars(repo))
            put(far, "WORDS = 4\n")
            put(own, "import sys\nsys.exit(0)  # touched too, and innocent\n")
            bad += ["spoke before the repair"] * bool(saw([(name, False)], repo))
            bad += ["the index was touched"] * bool(git(repo, "diff", "--cached", "--name-only"))
            put(far, "WORDS = 3  # and more\n")
            said = saw([(name, True)], repo)
            got = scars(repo)
            bad += [f"the scar is wrong: {got} {said}"] * (len(got) != 1 or len(said) != 1 or got[0]["touched"] != "loadout/kits/x/x.table/*"
                                                           or got[0]["broke"] != near or got[0]["what"] != "no words found" or not got[0]["hidden"])
            bad += ["told twice"] * bool(saw([(name, True)], repo))
            put(far, "WORDS = 4\n")
            saw([(name, False)], repo)
            put(far, "WORDS = 3\n")
            bad += ["the same scar was written twice"] * (bool(saw([(name, True)], repo)) or len(scars(repo)) != 1)
            put(near, reader.replace("WORDS = 3", "WORDS = 9"))
            saw([(name, False)], repo)
            put(near, reader)
            bad += ["a piece that broke itself left a scar"] * (bool(saw([(name, True)], repo)) or len(scars(repo)) != 1)
            put(far, "WORDS = 4\n")
            os.environ["CI"] = "true"
            saw([(name, False)], repo)
            del os.environ["CI"]
            bad += ["noted a red in CI, where nothing is repaired"] * (name in (Path(repo) / ".git" / NOTED).read_text(encoding="utf-8"))
        finally:
            os.environ.update(held)
        bad += ["a scar is not found from both ends"] * any(len(about(p, repo)) != 1 for p in (far, "x.table", near, "y.reader"))
        bad += ["found where there is none"] * bool(about(own, repo))
        subprocess.run(["git", "-C", str(repo), "rm", "-rqf", far], check=True)
        bad += ["a scar of a file that is gone is not stale"] * (len(stale(repo)) != 1)
        put("loadout/kits/w/w.calls/w.py", "import table  # noqa\n")
        bad += ["an open link was called hidden, or a hidden one open"] * (not named(repo, "loadout/kits/w/w.calls/w.py", "loadout/kits/x/x.table/table.py") or named(repo, own, far))
    bad += [f"a row here cannot be read: {line[:80]}" for line in rowsGHM.lines(ROOT / LOG) if line.strip() and len(line.split(" | ")) != 4]
    print("\n".join("  " + b for b in bad) + "\nSCARS FAILED" if bad else f"SCARS OK ({len(scars())} rows, {len(stale())} stale)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) > 1 or argv and argv[0].startswith("-") and argv[0] not in ("--json", "--stale"):
        print(__doc__)
        return 2
    rows = stale() if argv == ["--stale"] else about(argv[0]) if argv and argv[0] != "--json" else scars()
    if argv == ["--json"]:
        print(json.dumps(rows, indent=1))
    else:
        print("\n".join(f"{'' if s['hidden'] else '(open) '}{s['touched']} -> {s['broke']}: {s['what']}  [{s['how']} {s['date']}]" for s in rows) or "no scars")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
