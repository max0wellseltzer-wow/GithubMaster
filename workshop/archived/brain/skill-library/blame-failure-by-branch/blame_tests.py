"""blame_tests - which merged branch makes each failing test red? Run only those tests on the base and on each
branch ALONE (one detached worktree per ref, one test process at a time) and print a blame table.

    python blame_tests.py --repo R --base origin/main --branches b1,b2[,...] --test ID [--test ID ...]
                          [--merged HEAD] [--cmd "{python} -m pytest -q -p no:cacheprovider {test}"]
                          [--absent-codes 4,5] [--timeout 900] [--workdir DIR]
    python blame_tests.py single --mine MY_CLONE (--base-ref origin/master | --base-dir DIR) [--live C:\\Autotrade\\tv-x]
                          --test ID [--test ID ...]      # ONE change: is it my change, the clone's location, or old?
    python blame_tests.py --selftest

{python} is this interpreter, {test} the test id; the command runs with the worktree as its working directory.
Exit code 0 = PASS, one of --absent-codes = ABSENT (the test does not exist on that ref; pytest: 4/5), else FAIL.
Verdict per test:
  PRE-EXISTING   red on the base already: not any branch's fault
  BLAME b        green on base, red on branch b alone (several names = each breaks it alone)
  INTERACTION    green on base and on every branch alone; red on --merged (the combination breaks it)
  NOT-REPRODUCED green everywhere, including --merged if given (flaky, or depends on the full-suite order/state)
Worktrees go under --workdir (default: a temp dir) and are removed and pruned at the end, also on errors.
Exit: 0 table printed, 2 bad args / git error.
"""
from __future__ import annotations

import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


class GitError(Exception):
    pass


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if r.returncode != 0:
        raise GitError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace").strip()


def _rmtree(p: Path) -> None:
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if not p.exists():
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=onerr)
    else:
        shutil.rmtree(p, onerror=onerr)


def run_one(cmd: str, test: str, cwd: Path, absent: set, timeout: int) -> str:
    argv = [tok.replace("{python}", sys.executable).replace("{test}", test) for tok in shlex.split(cmd, posix=True)]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        rc = subprocess.run(argv, cwd=cwd, capture_output=True, timeout=timeout, env=env).returncode
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    return "PASS" if rc == 0 else ("ABSENT" if rc in absent else "FAIL")


def verdict(row: dict, base: str, branches: list, merged: str | None) -> str:
    red = ("FAIL", "TIMEOUT")
    if row[base] in red:
        return "PRE-EXISTING"
    guilty = [b for b in branches if row[b] in red]
    if guilty:
        return "BLAME " + ", ".join(guilty)
    if merged and row.get(merged) in red:
        return "INTERACTION"
    return "NOT-REPRODUCED"


def blame(repo: Path, base: str, branches: list, tests: list, cmd: str, merged: str | None = None,
          absent: set = frozenset({4, 5}), timeout: int = 900, workdir: Path | None = None) -> dict:
    refs = [base] + branches + ([merged] if merged else [])
    for ref in refs:
        _git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}")
    own = workdir is None
    work = Path(tempfile.mkdtemp(prefix="blame_wt_")) if own else Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    table = {t: {} for t in tests}
    made = []
    try:
        for i, ref in enumerate(refs):
            wt = work / f"wt{i}"
            _git(repo, "worktree", "add", "--detach", "-f", str(wt), ref)
            made.append(wt)
            for t in tests:                                   # strictly one test process at a time
                table[t][ref] = run_one(cmd, t, wt, set(absent), timeout)
            _git(repo, "worktree", "remove", "--force", str(wt))
            made.remove(wt)
    finally:
        for wt in made:
            subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(wt)], capture_output=True)
            _rmtree(wt)
        subprocess.run(["git", "-C", str(repo), "worktree", "prune"], capture_output=True)
        if own:
            _rmtree(work)
    return {"refs": refs, "rows": {t: dict(row, verdict=verdict(row, base, branches, merged))
                                   for t, row in table.items()}}


def single_verdict(mine: str, base: str, live: str | None) -> str:
    red = ("FAIL", "TIMEOUT")
    if mine not in red:
        return "NOT-REPRODUCED" if mine == "PASS" else mine
    if base == "ABSENT":
        return "NEW-TEST (red in mine, absent on base)"
    if base not in red:
        return "MINE (green on base, red with my change)"
    if live is None:
        return "NOT-MINE (red on base too: pre-existing or the clone's location - add --live)"
    if live in red:
        return "PRE-EXISTING (red live too)"
    if live == "PASS":
        return "LOCATION (red in both clones, green live: scratch layout - land-a-change sibling_preflight.py)"
    return f"NOT-MINE (live {live})"


def single(mine: Path, tests: list, cmd: str, base_ref: str | None = None, base_dir: Path | None = None,
           live: Path | None = None, absent: set = frozenset({4, 5}), timeout: int = 900) -> dict:
    """Single-change mode (2026-10-21, L5330 and L7368: "whether they come from my change or from this clone's
    location"). Runs each failing test in MY clone, in a BASE clone (a detached worktree of my clone's repo at
    base_ref, made as a SIBLING of my clone so it shares the scratch location; or an existing --base-dir), and
    optionally in the LIVE checkout. One test process at a time; the base worktree is removed and pruned after."""
    if (base_ref is None) == (base_dir is None):
        raise GitError("give exactly one of --base-ref or --base-dir")
    made = None
    if base_ref:
        _git(mine, "rev-parse", "--verify", f"{base_ref}^{{commit}}")
        made = mine.parent / f"{mine.name}_blamebase_{os.getpid()}"
        _git(mine, "worktree", "add", "--detach", "-f", str(made), base_ref)
        base_dir = made
    cols = {"mine": mine, "base": base_dir}
    if live:
        cols["live"] = live
    rows = {t: {} for t in tests}
    try:
        for name, d in cols.items():
            for t in tests:
                rows[t][name] = run_one(cmd, t, d, set(absent), timeout)
    finally:
        if made:
            subprocess.run(["git", "-C", str(mine), "worktree", "remove", "--force", str(made)], capture_output=True)
            _rmtree(made)
            subprocess.run(["git", "-C", str(mine), "worktree", "prune"], capture_output=True)
    for t, r in rows.items():
        r["verdict"] = single_verdict(r["mine"], r["base"], r.get("live"))
    return {"refs": list(cols), "rows": rows}


def render(rep: dict) -> str:
    refs = rep["refs"]
    w = max([len(t) for t in rep["rows"]] + [4])
    lines = ["test".ljust(w) + "  " + "  ".join(r[-18:].ljust(9) for r in refs) + "  verdict"]
    for t, row in rep["rows"].items():
        lines.append(t.ljust(w) + "  " + "  ".join(row[r].ljust(max(9, len(r[-18:]))) for r in refs)
                     + "  " + row["verdict"])
    return "\n".join(lines)


# ---------------------------------------------------------------- selftest ----------------------------------------

def _sandbox() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="blame_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


CHECK = '''import sys
from pathlib import Path
t = sys.argv[1]
flags = set(Path("flags.txt").read_text(encoding="utf-8").split())
if t not in {"t1", "t2", "t3", "t4"}:
    sys.exit(5)
if t == "t3":
    sys.exit(1 if {"half-a", "half-b"} <= flags else 0)
sys.exit(1 if t + "-broken" in flags else 0)
'''


CHECK1 = '''import sys
from pathlib import Path
t = sys.argv[1]
flags = set(Path("flags.txt").read_text(encoding="utf-8").split())
if t == "t6":
    sys.exit(0 if (Path.cwd().parent / "SIBLING").exists() else 1)
if t == "t7":
    sys.exit(1 if "t7-exists" in flags else 5)
if t not in {"t1", "t2", "t3", "t4"}:
    sys.exit(5)
sys.exit(1 if t + "-broken" in flags else 0)
'''


def _selftest() -> bool:
    ok = {}
    tmp = _sandbox()
    try:
        r = tmp / "repo"
        r.mkdir()
        _git(r, "init", "-q")
        (r / "check.py").write_text(CHECK, encoding="utf-8")
        (r / "flags.txt").write_text("t4-broken\n", encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "base")

        def branch(name: str, add: str) -> None:
            _git(r, "checkout", "-qb", name, "main")
            (r / "flags.txt").write_text("t4-broken\n" + add + "\n", encoding="utf-8")
            _git(r, "commit", "-qam", name)
        branch("a", "t1-broken")
        branch("b", "t2-broken")
        branch("c", "half-a")
        branch("d", "half-b")
        _git(r, "checkout", "-qb", "merged", "main")
        (r / "flags.txt").write_text("t4-broken\nt1-broken\nt2-broken\nhalf-a\nhalf-b\n", encoding="utf-8")
        _git(r, "commit", "-qam", "merged tree")
        _git(r, "checkout", "-q", "main")
        rep = blame(r, "main", ["a", "b", "c", "d"], ["t1", "t2", "t3", "t4", "t9"], "{python} check.py {test}",
                    merged="merged")
        v = {t: row["verdict"] for t, row in rep["rows"].items()}
        ok["t1 red only on branch a -> BLAME a"] = v["t1"] == "BLAME a"
        ok["t2 red only on branch b -> BLAME b"] = v["t2"] == "BLAME b"
        ok["t3 green on c and d alone, red merged -> INTERACTION"] = v["t3"] == "INTERACTION"
        ok["t4 red on base -> PRE-EXISTING"] = v["t4"] == "PRE-EXISTING"
        ok["t9 absent everywhere (exit 5) -> ABSENT cells, NOT-REPRODUCED"] = (
            rep["rows"]["t9"]["main"] == "ABSENT" and v["t9"] == "NOT-REPRODUCED")
        ok["worktrees removed and pruned"] = _git(r, "worktree", "list").count("\n") == 0
        ok["live checkout untouched (still on main, clean)"] = (_git(r, "rev-parse", "--abbrev-ref", "HEAD") == "main"
                                                              and _git(r, "status", "--porcelain") == "")
        try:
            blame(r, "main", ["nope"], ["t1"], "{python} check.py {test}")
            ok["unknown ref refused before any worktree"] = False
        except GitError:
            ok["unknown ref refused before any worktree"] = True
        ok["table renders every test"] = all(t in render(rep) for t in ("t1", "t2", "t3", "t4", "t9"))
        # ---- single-change mode: base clone vs my clone vs live
        (r / "check.py").write_text(CHECK1, encoding="utf-8")
        _git(r, "commit", "-qam", "single-mode checker")
        scratch, livep = tmp / "scratch", tmp / "liveroot"
        scratch.mkdir()
        livep.mkdir()
        (livep / "SIBLING").write_text("", encoding="utf-8")
        subprocess.run(["git", "clone", "-q", str(r), str(scratch / "mine")], check=True, capture_output=True)
        subprocess.run(["git", "clone", "-q", str(r), str(livep / "repo")], check=True, capture_output=True)
        mine = scratch / "mine"
        (mine / "flags.txt").write_text("t4-broken\nt1-broken\nt7-exists\n", encoding="utf-8")
        _git(mine, "commit", "-qam", "my change")
        s = single(mine, ["t1", "t4", "t6", "t7", "t9"], "{python} check.py {test}", base_ref="origin/main",
                   live=livep / "repo")
        sv = {t: row["verdict"].split(" ")[0] for t, row in s["rows"].items()}
        ok["single: red only with my change -> MINE"] = sv["t1"] == "MINE"
        ok["single: red on base and live -> PRE-EXISTING"] = sv["t4"] == "PRE-EXISTING"
        ok["single: red in both clones, green live -> LOCATION"] = sv["t6"] == "LOCATION"
        ok["single: new test red, absent on base -> NEW-TEST"] = sv["t7"] == "NEW-TEST"
        ok["single: base worktree removed and pruned; my clone clean"] = (
            _git(mine, "worktree", "list").count("\n") == 0 and _git(mine, "status", "--porcelain") == ""
            and not any(p.name.startswith("mine_blamebase_") for p in scratch.iterdir()))
        s2 = single(mine, ["t4"], "{python} check.py {test}", base_ref="origin/main")
        ok["planted: without --live a base-red test is NOT-MINE, never MINE"] = \
            s2["rows"]["t4"]["verdict"].startswith("NOT-MINE")
    finally:
        _rmtree(tmp)
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if argv[:1] == ["single"]:
        so = {"--mine": None, "--base-ref": None, "--base-dir": None, "--live": None,
              "--cmd": "{python} -m pytest -q -p no:cacheprovider {test}", "--absent-codes": "4,5", "--timeout": "900"}
        tests, i = [], 1
        while i < len(argv):
            a = argv[i]
            if i + 1 >= len(argv) or (a not in so and a != "--test"):
                print(f"bad argument {a}")
                return 2
            if a == "--test":
                tests.append(argv[i + 1])
            else:
                so[a] = argv[i + 1]
            i += 2
        if not so["--mine"] or not tests:
            print(__doc__)
            return 2
        try:
            rep = single(Path(so["--mine"]), tests, so["--cmd"], so["--base-ref"],
                         Path(so["--base-dir"]) if so["--base-dir"] else None,
                         Path(so["--live"]) if so["--live"] else None,
                         {int(x) for x in so["--absent-codes"].split(",") if x}, int(so["--timeout"]))
        except GitError as e:
            print(f"ERROR {e}")
            return 2
        print(render(rep))
        return 0
    o = {"--repo": ".", "--base": "origin/main", "--branches": "", "--merged": None,
         "--cmd": "{python} -m pytest -q -p no:cacheprovider {test}", "--absent-codes": "4,5", "--timeout": "900",
         "--workdir": None}
    tests, i = [], 0
    while i < len(argv):
        a = argv[i]
        if i + 1 >= len(argv) or (a not in o and a != "--test"):
            print(f"bad argument {a}")
            return 2
        if a == "--test":
            tests.append(argv[i + 1])
        else:
            o[a] = argv[i + 1]
        i += 2
    branches = [b for b in o["--branches"].split(",") if b]
    if not branches or not tests:
        print(__doc__)
        return 2
    try:
        rep = blame(Path(o["--repo"]), o["--base"], branches, tests, o["--cmd"], o["--merged"],
                    {int(x) for x in o["--absent-codes"].split(",") if x}, int(o["--timeout"]),
                    Path(o["--workdir"]) if o["--workdir"] else None)
    except GitError as e:
        print(f"ERROR {e}")
        return 2
    print(render(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
