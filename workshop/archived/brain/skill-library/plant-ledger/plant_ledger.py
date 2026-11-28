"""plant_ledger - keep planted-bug specs as a manifest, sweep them in a TEMP COPY, and ratchet the kill count.

The target tree is never modified: each sweep copies --root into a fresh temp dir, applies one plant at a time there
(first occurrence, byte exact, CRLF-tolerant), runs that file's test command inside the copy, restores the copy, and
deletes the copy at the end. Verdicts: KILLED / SURVIVED / MISSING (old text gone) / TIMEOUT / BASELINE_RED (the
test command already fails on the unplanted copy, so the plant cannot be judged).

Every sweep appends one hash-chained line to a JSONL ledger. The RATCHET: the kill count of a manifest may only rise;
a sweep that kills fewer than the best earlier sweep, or lets a previously killed plant survive, exits 2.

    python plant_ledger.py import old_plants.json --test "{python} -m pytest -q tests/test_x.py" --out manifest.json
    python plant_ledger.py sweep manifest.json --root REPO --ledger plants.ledger.jsonl
    python plant_ledger.py check manifest.json --root REPO       # read-only: MISSING / AMBIGUOUS old texts
    python plant_ledger.py show plants.ledger.jsonl
    python plant_ledger.py --selftest

Manifest: {"name": "...", "tests": {"tools/x.py": ["{python}", "-m", "pytest", "-q", "tests/test_x.py"]},
           "plants": [{"id": "x-1", "file": "tools/x.py", "old": "...", "new": "...", "test": optional cmd}]}
A command is a list (preferred) or a string (run through the shell). "{python}" becomes this interpreter.
Exit: 0 every plant KILLED, 1 survivors/missing/timeouts/baseline red, 2 ratchet broken or bad input.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "venv", "node_modules", ".pytest_cache",
                                ".mypy_cache")


def _cmd(cmd):
    if isinstance(cmd, str):
        return cmd.replace("{python}", f'"{sys.executable}"'), True
    return [sys.executable if c == "{python}" else c for c in cmd], False


def _purge_bytecode(root):
    """Drop every __pycache__ under the temp work copy. A same-size plant written within the same second as the last
    run keeps the source mtime+size the .pyc was stamped with, so Python would run the stale (unplanted) bytecode and
    the plant would falsely SURVIVE (seen 2026-10-16: the selftest flaked 4 FAILED on alternate runs)."""
    for d in sorted(Path(root).rglob("__pycache__"), reverse=True):
        shutil.rmtree(d, ignore_errors=True)


def _run(cmd, cwd, timeout):
    c, shell = _cmd(cmd)
    _purge_bytecode(cwd)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")    # ignored under python -I, hence the purge above
    try:
        r = subprocess.run(c, cwd=str(cwd), shell=shell, capture_output=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=env)
        return r.returncode
    except subprocess.TimeoutExpired:
        return None


def _locate(data: bytes, old: str):
    """Return (bytes_to_replace, count) - tries the text as given, then with CRLF line endings."""
    ob = old.encode("utf-8")
    if ob and ob in data:
        return ob, data.count(ob)
    crlf = old.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
    if crlf and crlf in data:
        return crlf, data.count(crlf)
    return None, 0


def load_manifest(path) -> dict:
    m = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(m, list):
        m = {"plants": m}
    m.setdefault("name", Path(path).stem)
    m.setdefault("tests", {})
    seen = set()
    for i, p in enumerate(m["plants"]):
        p.setdefault("id", f"{m['name']}-{i + 1}")
        if p["id"] in seen:
            raise ValueError(f"duplicate plant id {p['id']}")
        seen.add(p["id"])
        for k in ("file", "old", "new"):
            if k not in p:
                raise ValueError(f"plant {p['id']} lacks {k!r}")
        if "test" not in p and p["file"] not in m["tests"]:
            raise ValueError(f"plant {p['id']}: no test command for {p['file']}")
    return m


def sweep(manifest: dict, root, timeout: float = 300) -> list:
    root = Path(root).resolve()
    tmp = Path(tempfile.mkdtemp(prefix="plantledger_"))
    work = tmp / "work"
    results = []
    try:
        shutil.copytree(root, work, ignore=IGNORE)
        baseline = {}
        for p in manifest["plants"]:
            cmd = p.get("test") or manifest["tests"][p["file"]]
            key = json.dumps(cmd)
            if key not in baseline:
                baseline[key] = _run(cmd, work, timeout)
            target = work / p["file"]
            res = {"id": p["id"], "file": p["file"]}
            if baseline[key] != 0:
                res["verdict"] = "BASELINE_RED"
                results.append(res)
                continue
            if not target.is_file():
                res["verdict"] = "MISSING"
                res["why"] = "file not found"
                results.append(res)
                continue
            data = target.read_bytes()
            ob, count = _locate(data, p["old"])
            if ob is None:
                res["verdict"] = "MISSING"
                res["why"] = "old text not in file"
                results.append(res)
                continue
            nb = p["new"].encode("utf-8")
            if ob != p["old"].encode("utf-8"):
                nb = p["new"].replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")
            res["matches"] = count
            try:
                target.write_bytes(data.replace(ob, nb, 1))
                rc = _run(cmd, work, timeout)
            finally:
                target.write_bytes(data)
            res["verdict"] = "TIMEOUT" if rc is None else ("KILLED" if rc != 0 else "SURVIVED")
            results.append(res)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return results


def _last_lines(ledger: Path):
    if not ledger.is_file():
        return []
    return [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines() if x.strip()]


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def record(ledger, manifest: dict, results: list) -> dict:
    """Append one chained record; return {record, ratchet_broken, regressions, best_before}."""
    ledger = Path(ledger)
    rows = _last_lines(ledger)
    prev = rows[-1]["sha"] if rows else "0" * 64
    same = [r for r in rows if r["manifest"] == manifest["name"]]
    best = max((r["killed"] for r in same), default=0)
    last = same[-1]["verdicts"] if same else {}
    verdicts = {r["id"]: r["verdict"] for r in results}
    killed = sum(v == "KILLED" for v in verdicts.values())
    regress = sorted(i for i, v in last.items() if v == "KILLED" and verdicts.get(i) not in (None, "KILLED"))
    rec = {"ts": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "manifest": manifest["name"],
           "n": len(results), "killed": killed,
           "survived": sum(v == "SURVIVED" for v in verdicts.values()),
           "missing": sum(v == "MISSING" for v in verdicts.values()),
           "other": sum(v in ("TIMEOUT", "BASELINE_RED") for v in verdicts.values()),
           "verdicts": verdicts, "prev": prev}
    rec["sha"] = _sha(json.dumps(rec, sort_keys=True))
    with ledger.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return {"record": rec, "ratchet_broken": killed < best or bool(regress), "regressions": regress,
            "best_before": best}


def verify_chain(ledger) -> list:
    """Return problems: a line whose sha does not match its content or whose prev is not the line before."""
    out, prev = [], "0" * 64
    for i, r in enumerate(_last_lines(Path(ledger)), 1):
        body = {k: v for k, v in r.items() if k != "sha"}
        if _sha(json.dumps(body, sort_keys=True)) != r.get("sha"):
            out.append(f"line {i}: content does not match its sha (edited after writing)")
        if r.get("prev") != prev:
            out.append(f"line {i}: prev does not chain to line {i - 1}")
        prev = r.get("sha")
    return out


def format_report(results, rat=None) -> str:
    lines = [f"{'id':<22} {'verdict':<13} file"]
    for r in results:
        extra = f"  ({r['why']})" if r.get("why") else (f"  [old text matches {r['matches']}x - first used]"
                                                          if r.get("matches", 1) > 1 else "")
        lines.append(f"{r['id']:<22} {r['verdict']:<13} {r['file']}{extra}")
    k = sum(r["verdict"] == "KILLED" for r in results)
    lines.append(f"{len(results)} planted bugs: {k} killed, {sum(r['verdict'] == 'SURVIVED' for r in results)} "
                 f"survived, {sum(r['verdict'] == 'MISSING' for r in results)} missing, "
                 f"{sum(r['verdict'] in ('TIMEOUT', 'BASELINE_RED') for r in results)} timeout/baseline-red")
    if rat:
        if rat["ratchet_broken"]:
            lines.append(f"RATCHET BROKEN: killed {rat['record']['killed']} < best {rat['best_before']}"
                         + (f"; previously killed now not: {', '.join(rat['regressions'])}" if rat["regressions"] else ""))
        else:
            lines.append(f"ratchet ok (best before {rat['best_before']}, now {rat['record']['killed']})")
    return "\n".join(lines)


def import_plants(paths, test, out, name=None) -> dict:
    plants, tests = [], {}
    for p in paths:
        stem = Path(p).stem
        for i, c in enumerate(json.loads(Path(p).read_text(encoding="utf-8-sig")), 1):
            plants.append({"id": c.get("id", f"{stem}-{i}"), "file": c["file"], "old": c["old"], "new": c["new"]})
            tests.setdefault(c["file"], test)
    m = {"name": name or Path(out).stem, "tests": tests, "plants": plants}
    Path(out).write_bytes((json.dumps(m, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    return m


# ---------------------------------------------------------------- selftest
def _tree_hash(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            h.update(str(p.relative_to(root)).encode() + p.read_bytes())
    return h.hexdigest()


def _selftest() -> int:
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    tmp = Path(tempfile.mkdtemp(prefix="plantledger_st_"))
    try:
        proj = tmp / "proj"
        proj.mkdir()
        (proj / "mod.py").write_bytes(b"def clamp(x, lo, hi):\r\n    if x < lo:\r\n        return lo\r\n"
                                      b"    if x > hi:\r\n        return hi\r\n    return x\r\n")
        (proj / "test_mod.py").write_text("import sys\nfrom mod import clamp\n"
                                          "ok = clamp(5, 0, 3) == 3 and clamp(-1, 0, 3) == 0 and clamp(2, 0, 3) == 2\n"
                                          "sys.exit(0 if ok else 1)\n", encoding="utf-8")
        before = _tree_hash(proj)
        mpath = tmp / "manifest.json"
        mpath.write_text(json.dumps({"name": "clamp", "tests": {"mod.py": ["{python}", "test_mod.py"]}, "plants": [
            {"id": "c-hi", "file": "mod.py", "old": "        return hi\n", "new": "        return lo\n"},
            {"id": "c-lt", "file": "mod.py", "old": "if x < lo:", "new": "if x <= lo:"},
            {"id": "c-gone", "file": "mod.py", "old": "return max(lo, x)", "new": "return x"},
        ]}), encoding="utf-8")
        m = load_manifest(mpath)
        res = sweep(m, proj, timeout=60)
        v = {r["id"]: r["verdict"] for r in res}
        check("multi-line plant matched through CRLF and KILLED", v.get("c-hi") == "KILLED")
        check("equivalent boundary plant SURVIVED", v.get("c-lt") == "SURVIVED")
        check("stale old text is MISSING, not skipped", v.get("c-gone") == "MISSING")
        check("target tree byte-identical after sweep", _tree_hash(proj) == before)
        ledger = tmp / "l.jsonl"
        r1 = record(ledger, m, res)
        check("first record: ratchet ok, killed 1", not r1["ratchet_broken"] and r1["record"]["killed"] == 1)
        # weaken the test in the target -> the c-hi plant now survives -> ratchet must break
        (proj / "test_mod.py").write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        r2 = record(ledger, m, sweep(m, proj, timeout=60))
        check("weakened test breaks the ratchet and names the regression",
              r2["ratchet_broken"] and r2["regressions"] == ["c-hi"])
        check("ledger chain verifies", verify_chain(ledger) == [])
        l2 = tmp / "l2.jsonl"
        mm = {"name": "swap"}
        record(l2, mm, [{"id": "a", "verdict": "KILLED"}, {"id": "b", "verdict": "SURVIVED"}])
        rs = record(l2, mm, [{"id": "a", "verdict": "SURVIVED"}, {"id": "b", "verdict": "KILLED"}])
        check("same kill count but a killed plant now survives -> ratchet broken",
              rs["ratchet_broken"] and rs["regressions"] == ["a"])
        lines = ledger.read_text(encoding="utf-8").splitlines()
        lines[0] = lines[0].replace('"killed": 1', '"killed": 9')
        ledger.write_text("\n".join(lines) + "\n", encoding="utf-8")
        check("edited ledger line detected", any("content" in p for p in verify_chain(ledger)))
        (proj / "test_mod.py").write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
        v3 = {r["id"]: r["verdict"] for r in sweep(m, proj, timeout=60)}
        check("red baseline -> BASELINE_RED, never KILLED", v3.get("c-hi") == "BASELINE_RED")
        old = tmp / "x_plants.json"
        old.write_text('[{"file":"mod.py","old":"a","new":"b"},{"file":"mod.py","old":"c","new":"d"}]',
                       encoding="utf-8")
        mi = import_plants([old], ["{python}", "test_mod.py"], tmp / "imp.json")
        check("import gives ids and test map", [p["id"] for p in mi["plants"]] == ["x_plants-1", "x_plants-2"]
              and load_manifest(tmp / "imp.json")["tests"]["mod.py"][1] == "test_mod.py")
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
    cmd, rest = argv[0], argv[1:]

    def opt(name, default=None):
        if name in rest:
            i = rest.index(name)
            v = rest[i + 1]
            del rest[i:i + 2]
            return v
        return default
    try:
        if cmd == "sweep":
            root, ledger, timeout = opt("--root", "."), opt("--ledger"), float(opt("--timeout", "300"))
            m = load_manifest(rest[0])
            res = sweep(m, root, timeout)
            rat = record(ledger, m, res) if ledger else None
            print(format_report(res, rat))
            if rat and rat["ratchet_broken"]:
                return 2
            return 0 if all(r["verdict"] == "KILLED" for r in res) else 1
        if cmd == "import":
            test, out = opt("--test"), opt("--out")
            m = import_plants(rest, test, out)
            print(f"wrote {out}: {len(m['plants'])} plants, {len(m['tests'])} files")
            return 0
        if cmd == "check":            # read-only: does each plant's old text still match the target once?
            root = Path(opt("--root", "."))
            m = load_manifest(rest[0])
            bad = 0
            for p in m["plants"]:
                f = root / p["file"]
                n = _locate(f.read_bytes(), p["old"])[1] if f.is_file() else 0
                state = "OK" if n == 1 else ("MISSING" if n == 0 else f"AMBIGUOUS x{n}")
                bad += state != "OK"
                if state != "OK":
                    print(f"{p['id']:<22} {state:<12} {p['file']}")
            print(f"{len(m['plants'])} plants: {len(m['plants']) - bad} match once, {bad} need fixing")
            return 0 if not bad else 1
        if cmd == "show":
            for r in _last_lines(Path(rest[0])):
                print(f"{r['ts']} {r['manifest']:<20} n={r['n']} killed={r['killed']} survived={r['survived']} "
                      f"missing={r['missing']}")
            probs = verify_chain(rest[0])
            print("chain ok" if not probs else "\n".join(probs))
            return 0 if not probs else 2
    except (ValueError, KeyError, IndexError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
