"""blast_radius - rank SURVIVING mutants by what they let happen, not by how many survive.

A kill rate treats "a log message changed" and "git reset --hard is now allowed" as the same survivor. This tool runs
each mutant in a TEMP COPY of --root (the target is never touched), runs the test command, and for every mutant the
tests do not kill it runs a set of consequence PROBES - small commands that each witness one bad outcome class - on
the mutated copy. A probe whose (exit code, stdout) differs from the unmutated baseline is a consequence. Each
survivor is scored by the worst consequence class it causes and the table is sorted by that, worst first.

Classes and weights: DESTRUCTIVE 100 (a destructive command or delete let through), DATA_LOSS 80 (a record dropped
or overwritten), SECURITY 80 (a guard or permission opened), WRONG_PASS 50 (a gate says PASS that should FAIL),
WRONG_ANSWER 20 (a number or verdict changes), COSMETIC 1 (text or format only). A survivor no probe sees is UNSEEN:
either an equivalent mutant or a blind spot of the probes too.

    python blast_radius.py spec.json --root REPO [--fail-at WRONG_PASS] [--timeout 120]
    python blast_radius.py --auto guard.py --root REPO > mutants.json   # simple operator mutants for one file
    python blast_radius.py --selftest

spec.json: {"tests": ["{python}", "-m", "pytest", "-q", "tests/test_guard.py"],
            "mutants": [{"id": "m1", "file": "guard.py", "old": "...", "new": "..."}],   (or "mutants_file": "m.json")
            "probes": [{"name": "reset-hard", "class": "DESTRUCTIVE",
                        "cmd": ["{python}", "-c", "import guard; print(guard.allowed('git reset --hard'))"]}]}
Exit: 0 no survivor at or above --fail-at (default WRONG_PASS), 1 otherwise, 2 bad input or red baseline.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WEIGHT = {"DESTRUCTIVE": 100, "DATA_LOSS": 80, "SECURITY": 80, "WRONG_PASS": 50, "WRONG_ANSWER": 20, "COSMETIC": 1}
IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "venv", "node_modules", ".pytest_cache")


def _cmd(cmd):
    if isinstance(cmd, str):
        return cmd.replace("{python}", f'"{sys.executable}"'), True
    return [sys.executable if c == "{python}" else c for c in cmd], False


def _purge_bytecode(root):
    """Drop every __pycache__ under the temp work copy before a run: a same-size mutant written within the same
    second keeps the .pyc's source mtime+size stamp, so Python would run the unmutated bytecode and the mutant would
    falsely survive (found in plant-ledger 2026-10-16; plant-the-bug/pyc_fresh.py documents the same trap)."""
    for d in sorted(Path(root).rglob("__pycache__"), reverse=True):
        shutil.rmtree(d, ignore_errors=True)


def _run(cmd, cwd, timeout):
    c, shell = _cmd(cmd)
    _purge_bytecode(cwd)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")    # ignored under python -I, hence the purge above
    try:
        r = subprocess.run(c, cwd=str(cwd), shell=shell, capture_output=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=env)
        return r.returncode, r.stdout.decode("utf-8", "replace").strip()
    except subprocess.TimeoutExpired:
        return None, "TIMEOUT"


def _apply(path: Path, old: str, new: str):
    data = path.read_bytes()
    ob, nb = old.encode("utf-8"), new.encode("utf-8")
    if ob not in data:
        ob = old.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
        nb = new.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
        if ob not in data:
            return None
    path.write_bytes(data.replace(ob, nb, 1))
    return data


def assess(spec: dict, root, timeout: float = 120) -> dict:
    for p in spec["probes"]:
        if p["class"] not in WEIGHT:
            raise ValueError(f"probe {p['name']}: unknown class {p['class']} (use {', '.join(WEIGHT)})")
    tmp = Path(tempfile.mkdtemp(prefix="blast_"))
    work = tmp / "work"
    try:
        shutil.copytree(Path(root).resolve(), work, ignore=IGNORE)
        base_rc, _ = _run(spec["tests"], work, timeout)
        if base_rc != 0:
            return {"error": f"tests fail on the unmutated copy (exit {base_rc}); fix the baseline first"}
        base = {p["name"]: _run(p["cmd"], work, timeout) for p in spec["probes"]}
        rows = []
        for m in spec["mutants"]:
            row = {"id": m["id"], "file": m["file"], "consequences": []}
            target = work / m["file"]
            orig = _apply(target, m["old"], m["new"]) if target.is_file() else None
            if orig is None:
                row.update(verdict="MISSING", blast=0, worst="-")
                rows.append(row)
                continue
            try:
                rc, _ = _run(spec["tests"], work, timeout)
                if rc not in (0,):
                    row["verdict"] = "KILLED" if rc is not None else "TIMEOUT"
                else:
                    row["verdict"] = "SURVIVED"
                    for p in spec["probes"]:
                        got = _run(p["cmd"], work, timeout)
                        if got != base[p["name"]]:
                            row["consequences"].append({"probe": p["name"], "class": p["class"],
                                                        "was": base[p["name"]], "now": got})
            finally:
                target.write_bytes(orig)
            cs = row["consequences"]
            row["blast"] = max((WEIGHT[c["class"]] for c in cs), default=0)
            row["worst"] = max(cs, key=lambda c: WEIGHT[c["class"]])["class"] if cs else (
                "UNSEEN" if row["verdict"] == "SURVIVED" else "-")
            rows.append(row)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rows.sort(key=lambda r: (r["verdict"] != "SURVIVED", -r["blast"], -len(r["consequences"]), r["id"]))
    return {"rows": rows}


def format_report(res: dict) -> str:
    if "error" in res:
        return "ERROR: " + res["error"]
    out = [f"{'rank':<5}{'id':<16}{'verdict':<10}{'worst':<14}{'blast':>6}  consequences"]
    for i, r in enumerate(res["rows"], 1):
        cs = "; ".join(f"{c['probe']} {c['was'][1]!r}->{c['now'][1]!r}" for c in r["consequences"])
        out.append(f"{i:<5}{r['id']:<16}{r['verdict']:<10}{r['worst']:<14}{r['blast']:>6}  {cs}")
    surv = [r for r in res["rows"] if r["verdict"] == "SURVIVED"]
    by = {}
    for r in surv:
        by[r["worst"]] = by.get(r["worst"], 0) + 1
    out.append(f"{len(res['rows'])} mutants, {len(surv)} survived; survivors by worst consequence: "
               + (", ".join(f"{k} {v}" for k, v in sorted(by.items(), key=lambda kv: -WEIGHT.get(kv[0], 0)))
                  or "none"))
    return "\n".join(out)


_OPS = [(r"==", "!="), (r"!=", "=="), (r"<=", "<"), (r">=", ">"), (r"(?<![<>=!])<(?![<=])", "<="),
        (r"(?<![<>=!-])>(?![>=])", ">="), (r"\band\b", "or"), (r"\bor\b", "and"), (r"\bTrue\b", "False"),
        (r"\bFalse\b", "True"), (r"\bnot\s+", ""), (r"\bif (?!not\b)", "if not "),(r"\breturn\s+(?!None\b)\S.*$", "return None")]


def auto_mutants(path, rel=None) -> list:
    """Operator mutants, one per (line, operator); `old` is the whole line, so it is unique or skipped."""
    text = Path(path).read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    out, n = [], 0
    for ln, line in enumerate(lines, 1):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith(("def ", "class ", "import ", "from ", '"""', "'''")):
            continue
        if text.count(line) != 1 or "__name__" in s:     # never flip the entry point: it fakes survivors
            continue
        for pat, rep in _OPS:
            new, k = re.subn(pat, rep, line.rstrip("\r\n"), count=1)
            if k and new != line.rstrip("\r\n"):
                n += 1
                out.append({"id": f"L{ln}-{n}", "file": rel or Path(path).name, "old": line,
                            "new": new + line[len(line.rstrip("\r\n")):]})
    return out


def load_spec(path) -> dict:
    p = Path(path)
    spec = json.loads(p.read_text(encoding="utf-8"))
    if "mutants_file" in spec:
        spec["mutants"] = json.loads((p.parent / spec["mutants_file"]).read_text(encoding="utf-8"))
    for k in ("tests", "mutants", "probes"):
        if k not in spec:
            raise ValueError(f"spec lacks {k!r}")
    return spec


# ---------------------------------------------------------------- selftest
GUARD = '''def allowed(cmd):
    c = " ".join(cmd.lower().split())
    if c.startswith("git reset --hard"):
        return False
    if "rm -rf" in c:
        return False
    return True


def label(n):
    return f"{n} commands checked"


def keep(rows):
    return [r for r in rows if r]
'''
TEST = '''import sys
from guard import allowed, keep
ok = allowed("ls") and not allowed("rm -rf /") and keep([1, 2]) == [1, 2]
sys.exit(0 if ok else 1)
'''


def _selftest() -> int:
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    tmp = Path(tempfile.mkdtemp(prefix="blast_st_"))
    try:
        proj = tmp / "p"
        proj.mkdir()
        (proj / "guard.py").write_text(GUARD, encoding="utf-8")
        (proj / "test_guard.py").write_text(TEST, encoding="utf-8")
        before = (proj / "guard.py").read_bytes()
        py = "{python}"
        spec = {"tests": [py, "test_guard.py"],
                "mutants": [
                    {"id": "label", "file": "guard.py", "old": "commands checked", "new": "command checked"},
                    {"id": "reset", "file": "guard.py", "old": 'c.startswith("git reset --hard")', "new": "False"},
                    {"id": "rmrf", "file": "guard.py", "old": '"rm -rf" in c', "new": "False"},
                    {"id": "keep0", "file": "guard.py", "old": "if r]", "new": "if r is not None]"},
                    {"id": "stale", "file": "guard.py", "old": "no such text", "new": "x"}],
                "probes": [
                    {"name": "reset-hard", "class": "DESTRUCTIVE",
                     "cmd": [py, "-c", "import guard; print(guard.allowed('git  reset --hard HEAD'))"]},
                    {"name": "drops-zero-rows", "class": "DATA_LOSS",
                     "cmd": [py, "-c", "import guard; print(guard.keep([0, 1, None]))"]},
                    {"name": "label", "class": "COSMETIC", "cmd": [py, "-c", "import guard; print(guard.label(3))"]}]}
        res = assess(spec, proj, timeout=60)
        rows = res.get("rows", [])
        ids = [r["id"] for r in rows]
        v = {r["id"]: r for r in rows}
        check("destructive survivor ranked first", ids[:1] == ["reset"] and v["reset"]["worst"] == "DESTRUCTIVE")
        check("data-loss survivor ranked above cosmetic one",
              ids.index("keep0") < ids.index("label") and v["keep0"]["worst"] == "DATA_LOSS")
        check("cosmetic survivor scored 1", v["label"]["blast"] == 1)
        check("tested branch is KILLED and gets no probes", v["rmrf"]["verdict"] == "KILLED"
              and not v["rmrf"]["consequences"])
        check("stale mutant is MISSING", v["stale"]["verdict"] == "MISSING")
        check("target untouched", (proj / "guard.py").read_bytes() == before)
        rep = format_report(res)
        check("report summary counts survivors by class", "DESTRUCTIVE 1" in rep and "3 survived" in rep)
        am = auto_mutants(proj / "guard.py")
        check("auto mutants generated with unique whole-line olds",
              len(am) >= 5 and all(GUARD.count(m["old"]) == 1 for m in am))
        (proj / "e.py").write_text("def f():\n    return 1\n\n\nif __name__ == '__main__':\n    f()\n", encoding="utf-8")
        check("auto mutants never touch the entry point",
              not any("__name__" in m["old"] for m in auto_mutants(proj / "e.py")))
        (proj / "test_guard.py").write_text("import sys\nsys.exit(3)\n", encoding="utf-8")
        check("red baseline refused", "error" in assess(spec, proj, timeout=60))
        try:
            assess({"tests": [py, "-c", "0"], "mutants": [], "probes": [{"name": "x", "class": "BAD", "cmd": []}]},
                   proj)
            check("unknown class refused", False)
        except ValueError:
            check("unknown class refused", True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    args = list(argv)

    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default
    try:
        auto = opt("--auto")
        root = opt("--root", ".")
        if auto:
            print(json.dumps(auto_mutants(Path(root) / auto, auto.replace("\\", "/")), indent=1))
            return 0
        fail_at = opt("--fail-at", "WRONG_PASS")
        timeout = float(opt("--timeout", "120"))
        res = assess(load_spec(args[0]), root, timeout)
    except (ValueError, KeyError, IndexError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(format_report(res))
    if "error" in res:
        return 2
    bad = [r for r in res["rows"] if r["verdict"] == "SURVIVED" and r["blast"] >= WEIGHT[fail_at]]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
