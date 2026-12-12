"""measure - run the fix-tests command itself (loadout/kits/limit/run/run.fixtests/fixtests.py), unchanged and
unmocked, on bug fixtures, and record what it did.

    python -I -B measure.py --reps 3 --out rows.jsonl [--model haiku] [--fixtures a,b] [--settings]
    python -I -B measure.py --table rows.jsonl
    python -I -B measure.py --selftest

Fixtures: the 4 lace-4 fixtures (4 to 14 KB) and their lace-6 "lure" versions at 480 KB (3 stale copies of each file
the fix changes, plus unrelated modules). Each run works on a fresh temporary copy. A run is right when the command
says FIXED, the tests pass when run again here, and the files it changed are exactly the files the lace-4 reference
patch changes. Reviewers of lace-8 asked for this: the lace numbers came from drive.py's arm, not from the command.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent
CMD = RES.parent.parent / "loadout" / "kits" / "limit" / "run" / "run.fixtests" / "fixtests.py"
LACE4 = RES / "2026-12-04_lace-4-driver-limits"
LACE6 = RES / "2026-12-06_lace-6-size-threshold"
BASES = ["fx-datafile", "fx-deep", "fx-registry", "fx-twostage"]
FIXTURES = {**{b: LACE4 / "fixtures" / b for b in BASES}, **{f"{b}-lure-480k": LACE6 / "fixtures" / f"{b}-lure-480k" for b in BASES}}


def targets(base: str) -> list[str]:
    text = (LACE4 / "reference" / f"{base}.patch").read_text(encoding="utf-8")
    return sorted(m.split("\t")[0][2:] for m in re.findall(r"^\+\+\+ (\S+)", text, re.M))


def snapshot(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and not ({"__pycache__", ".pytest_cache", ".claude"} & set(p.relative_to(folder).parts))}


def changed(before: dict, after: dict) -> list[str]:
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))


def one(name: str, model: str, settings: bool) -> dict:
    base = name.replace("-lure-480k", "")
    with tempfile.TemporaryDirectory(prefix="fixtests-") as tmp:
        copy = Path(tmp) / name
        shutil.copytree(FIXTURES[name], copy, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        before = snapshot(copy)
        log = Path(tmp) / "log.jsonl"
        t0 = time.monotonic()
        p = subprocess.run([sys.executable, "-I", "-B", str(CMD), "--model", model, *(["--settings"] if settings else [])],
                           cwd=copy, capture_output=True, text=True, timeout=1200, stdin=subprocess.DEVNULL,
                           env={**os.environ, "FIXTESTS_LOG": str(log)})
        got = json.loads(log.read_text(encoding="utf-8").splitlines()[-1]) if log.is_file() else {"outcome": "NO LOG"}
        diff = changed(before, snapshot(copy))
        again = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=copy,
                               capture_output=True, text=True, timeout=300, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    want = targets(base)
    return {"fixture": name, "model": model, "settings": settings, "outcome": got.get("outcome"), "exit": p.returncode,
            "usd": got.get("usd"), "turns": got.get("turns"), "seconds": round(time.monotonic() - t0, 1),
            "tests_pass": again.returncode == 0, "changed": diff, "reference": want,
            "right": got.get("outcome") == "FIXED" and again.returncode == 0 and diff == want,
            "stdout": p.stdout[-300:]}


def table(rows: list[dict]) -> str:
    out = ["| fixture | runs | right | outcomes | changed = reference | mean $ | mean turns | mean s |", "|---" * 8 + "|"]
    for name in dict.fromkeys(r["fixture"] for r in rows):
        rs = [r for r in rows if r["fixture"] == name]
        outs = ", ".join(f"{k} {v}" for k, v in sorted(__import__("collections").Counter(r["outcome"] for r in rs).items()))
        out.append(f"| {name} | {len(rs)} | {sum(r['right'] for r in rs)}/{len(rs)} | {outs} | "
                   f"{sum(r['changed'] == r['reference'] for r in rs)}/{len(rs)} | {statistics.mean(r['usd'] or 0 for r in rs):.4f} | "
                   f"{statistics.mean(r['turns'] or 0 for r in rs):.1f} | {statistics.mean(r['seconds'] for r in rs):.1f} |")
    rs = rows
    out.append(f"| all | {len(rs)} | {sum(r['right'] for r in rs)}/{len(rs)} | | {sum(r['changed'] == r['reference'] for r in rs)}/{len(rs)} | "
               f"{statistics.mean(r['usd'] or 0 for r in rs):.4f} | {statistics.mean(r['turns'] or 0 for r in rs):.1f} | "
               f"{statistics.mean(r['seconds'] for r in rs):.1f} |")
    return "\n".join(out)


def selftest() -> int:
    bad = []
    bad += ["command"] if not CMD.is_file() else []
    bad += [f"fixture {n}"] if any(not p.is_dir() for n, p in FIXTURES.items()) else []
    bad += ["targets"] if targets("fx-twostage") != ["parcel/surcharge.py", "parcel/weights.py"] else []
    bad += ["changed"] if changed({"a": b"1", "b": b"2"}, {"a": b"1", "b": b"3", "c": b""}) != ["b", "c"] else []
    rows = [{"fixture": "x", "outcome": "FIXED", "right": True, "changed": ["a"], "reference": ["a"], "usd": 0.002, "turns": 5, "seconds": 9.0},
            {"fixture": "x", "outcome": "NOT FIXED", "right": False, "changed": [], "reference": ["a"], "usd": 0.004, "turns": 7, "seconds": 11.0}]
    bad += ["table"] if "| x | 2 | 1/2 | FIXED 1, NOT FIXED 1 | 1/2 | 0.0030 | 6.0 | 10.0 |" not in table(rows) else []
    print("measure selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    if "--selftest" in argv:
        return selftest()
    if "--table" in argv:
        print(table([json.loads(l) for l in Path(opt("--table")).read_text(encoding="utf-8").splitlines() if l.strip()]))
        return 0
    if "--out" not in argv:
        print(__doc__)
        return 2
    out, model, settings = Path(opt("--out")), opt("--model", "haiku"), "--settings" in argv
    names = opt("--fixtures", ",".join(FIXTURES)).split(",")
    for rep in range(int(opt("--reps", "3"))):
        for name in names:
            row = {**one(name, model, settings), "rep": rep}
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            print(json.dumps({k: row[k] for k in ("rep", "fixture", "outcome", "right", "usd", "changed")}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
