"""Score a text extractor against an answer key - right / wrong / none per set, Wilson intervals, a disjoint holdout,
miss triage, a per-case before/after diff and a hashed pre-registration. Pure stdlib, domain-free.

Cases file (JSONL, one object per line; utf-8 or utf-8-sig):
  {"id": "LITS-2023-04-17", "text": "...", "expected": "20", "forms": ["1-for-20", "1 for 20"]}
  {"id": "x2", "path": "docs/x2.txt", "expected": null}        # null = the right answer is "no answer"
  "path" is read relative to the cases file. "forms" (optional) are the strings that count as the answer being
  written in the text, for triage; default [expected].

Extractor: --call module:function   (function(text) -> str | None; module may be a .py path: C:/x/ext.py:extract)
           --cmd "python my_ext.py"  (text on stdin, stripped stdout is the answer, empty = none)

  python holdout_score.py prereg PREREG.md                       # lock: sha256 + time in PREREG.md.lock.json
  python holdout_score.py score --dev dev.jsonl [--holdout ho.jsonl] --call ext.py:extract
                          [--prereg PREREG.md] [--out RESULT.json] [--no-prereg]
  python holdout_score.py diff BEFORE.json AFTER.json            # exit 1 on any regression
  python holdout_score.py --selftest
Exit codes: 0 ok, 1 regression (diff), 2 refused (holdout overlaps dev, prereg missing or changed, bad input).
"""
from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path


class Refused(Exception):
    pass


# ---- input -----------------------------------------------------------------------------------------------------
def load_cases(path: Path) -> list[dict]:
    out, seen = [], set()
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        c = json.loads(line)
        if "id" not in c or "expected" not in c or ("text" not in c and "path" not in c):
            raise Refused(f"{path.name}:{n}: a case needs id, expected and text or path")
        cid = str(c["id"])
        if cid in seen:
            raise Refused(f"{path.name}:{n}: duplicate id {cid!r}")
        seen.add(cid)
        text = c["text"] if "text" in c else (path.parent / c["path"]).read_text(encoding="utf-8-sig", errors="replace")
        exp = None if c["expected"] is None else str(c["expected"])
        forms = [str(f) for f in c.get("forms") or ([] if exp is None else [exp])]
        out.append({"id": cid, "text": text, "expected": exp, "forms": forms})
    return out


def disjoint(dev: list[dict], hold: list[dict]) -> None:
    ids = {c["id"] for c in dev} & {c["id"] for c in hold}
    if ids:
        raise Refused(f"holdout is not disjoint: {len(ids)} id(s) also in dev: {sorted(ids)[:10]}")
    h = {hashlib.sha256(c["text"].encode()).hexdigest(): c["id"] for c in dev}
    same = [(c["id"], h[k]) for c in hold if (k := hashlib.sha256(c["text"].encode()).hexdigest()) in h]
    if same:
        raise Refused(f"holdout is not disjoint: {len(same)} holdout text(s) identical to a dev text: {same[:5]}")


def make_extractor(call: str | None, cmd: str | None):
    if bool(call) == bool(cmd):
        raise Refused("give exactly one of --call module:function or --cmd")
    if cmd:
        def run(text: str):
            p = subprocess.run(cmd, input=text, capture_output=True, text=True, encoding="utf-8", shell=True)
            if p.returncode != 0:
                raise RuntimeError(f"extractor command exit {p.returncode}: {p.stderr.strip()[:200]}")
            return p.stdout.strip() or None
        return run
    mod, _, fn = call.rpartition(":")
    if not mod or not fn:
        raise Refused(f"--call needs module:function, got {call!r}")
    if mod.endswith(".py") or "/" in mod or "\\" in mod:
        spec = importlib.util.spec_from_file_location(Path(mod).stem, mod)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    else:
        m = importlib.import_module(mod)
    f = getattr(m, fn)
    return lambda text: (None if (r := f(text)) is None or str(r).strip() == "" else str(r).strip())


# ---- scoring ---------------------------------------------------------------------------------------------------
def norm(s):
    return None if s is None else " ".join(str(s).split()).casefold()


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, mid - half), min(1.0, mid + half))


def triage(case: dict, got) -> str:
    """Why a case is not right: is the expected answer written in the text at all?"""
    low = case["text"].casefold()
    if case["expected"] is None:
        return "answered-when-none-expected"
    present = any(f.casefold() in low for f in case["forms"])
    got_present = got is not None and norm(got) in " ".join(low.split())
    if present:
        return "in-text-not-extracted" if got is None else "in-text-but-wrong-answer"
    if got_present:
        return "key-suspect (expected absent, extracted answer present: check the answer key)"
    return "absent-from-text"


def score_set(cases: list[dict], ext) -> dict:
    rows = []
    for c in cases:
        try:
            got, err = ext(c["text"]), None
        except Exception as e:                       # one crashing case is a wrong-free "none", recorded
            got, err = None, f"{type(e).__name__}: {e}"[:200]
        status = "right" if norm(got) == norm(c["expected"]) else ("none" if got is None else "wrong")
        row = {"id": c["id"], "expected": c["expected"], "got": got, "status": status}
        if status != "right":
            row["triage"] = triage(c, got)
        if err:
            row["error"] = err
        rows.append(row)
    n = len(rows)
    t = {k: sum(r["status"] == k for r in rows) for k in ("right", "wrong", "none")}
    lo, hi = wilson(t["right"], n)
    tri: dict[str, int] = {}
    for r in rows:
        if "triage" in r:
            tri[r["triage"]] = tri.get(r["triage"], 0) + 1
    return {"n": n, **t, "right_rate": round(t["right"] / n, 4) if n else None,
            "right_wilson95": [round(lo, 4), round(hi, 4)], "triage": tri, "rows": rows}


def lock_path(prereg: Path) -> Path:
    return prereg.with_name(prereg.name + ".lock.json")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def do_prereg(prereg: Path) -> dict:
    lp = lock_path(prereg)
    h = sha(prereg)
    if lp.exists():
        old = json.loads(lp.read_text(encoding="utf-8"))
        if old["sha256"] != h:
            raise Refused(f"{prereg.name} changed after it was locked at {old['locked_utc']} "
                          f"(locked {old['sha256'][:12]}, now {h[:12]}): write a new PREREG file instead")
        return old
    lock = {"file": prereg.name, "sha256": h, "locked_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    lp.write_text(json.dumps(lock, indent=1), encoding="utf-8")
    return lock


def check_prereg(prereg: Path) -> dict:
    lp = lock_path(prereg)
    if not lp.exists():
        raise Refused(f"no lock for {prereg.name}: run `prereg {prereg}` before the first score")
    old = json.loads(lp.read_text(encoding="utf-8"))
    if sha(prereg) != old["sha256"]:
        raise Refused(f"{prereg.name} changed after its lock at {old['locked_utc']}: the goalposts moved")
    return old


def do_score(dev: Path, hold: Path | None, call, cmd, prereg: Path | None, no_prereg: bool) -> dict:
    if prereg is None and not no_prereg:
        raise Refused("pass --prereg PREREG.md (locked first), or --no-prereg to say this is exploratory")
    lock = check_prereg(prereg) if prereg else None
    dcases = load_cases(dev)
    hcases = load_cases(hold) if hold else []
    if hold:
        disjoint(dcases, hcases)
    ext = make_extractor(call, cmd)
    res = {"extractor": call or cmd, "prereg": lock, "exploratory": lock is None,
           "scored_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sets": {"dev": score_set(dcases, ext)}}
    if hold:
        res["sets"]["holdout"] = score_set(hcases, ext)
    return res


def summary(res: dict) -> list[str]:
    out = []
    for name, s in res["sets"].items():
        lo, hi = s["right_wilson95"]
        out.append(f"{name:8} right {s['right']}  wrong {s['wrong']}  none {s['none']}  of {s['n']}  "
                   f"right rate {s['right_rate']} (Wilson 95% {lo:.3f}-{hi:.3f})")
        for k, v in sorted(s["triage"].items(), key=lambda kv: -kv[1]):
            out.append(f"         {v:3}  {k}")
    out.append("PREREG " + (f"{res['prereg']['file']} sha {res['prereg']['sha256'][:12]}" if res["prereg"]
                            else "none (exploratory)"))
    return out


def diff(before: dict, after: dict) -> tuple[list[str], int]:
    lines, regress = [], 0
    for name in sorted(set(before["sets"]) | set(after["sets"])):
        b = {r["id"]: r for r in before["sets"].get(name, {}).get("rows", [])}
        a = {r["id"]: r for r in after["sets"].get(name, {}).get("rows", [])}
        for cid in sorted(set(b) | set(a)):
            if cid not in a:
                lines.append(f"{name} {cid}: DROPPED (was {b[cid]['status']})")
                continue
            if cid not in b:
                lines.append(f"{name} {cid}: NEW ({a[cid]['status']})")
                continue
            sb, sa = b[cid]["status"], a[cid]["status"]
            if sb == sa and norm(b[cid]["got"]) == norm(a[cid]["got"]):
                continue
            if sb == "right":
                kind, regress = "REGRESSION", regress + 1
            elif sa == "right":
                kind = "FIXED"
            elif sb == "none" and sa == "wrong":
                kind, regress = "REGRESSION (none -> wrong: a wrong answer is worse than none)", regress + 1
            else:
                kind = "CHANGED"
            lines.append(f"{name} {cid}: {kind}  {sb} {b[cid]['got']!r} -> {sa} {a[cid]['got']!r}"
                         f"  expected {a[cid]['expected']!r}")
    lines.append(f"{regress} regression(s), {sum('FIXED' in l for l in lines)} fixed, {len(lines)} changed line(s)")
    return lines, regress


# ---- selftest --------------------------------------------------------------------------------------------------
TOY_V1 = "import re\ndef extract(t):\n    m = re.search(r'1-for-(\\d+)', t)\n    return m.group(1) if m else None\n"
TOY_V2 = ("import re\ndef extract(t):\n    m = re.search(r'1[- ]for[- ](\\d+)', t)\n"
          "    return m.group(1) if m and m.group(1) != '20' else None\n")      # planted regression: drops 20


def _selftest() -> bool:
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + name)
        ok &= bool(cond)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        d = Path(td)
        (d / "v1.py").write_text(TOY_V1, encoding="utf-8")
        (d / "v2.py").write_text(TOY_V2, encoding="utf-8")
        dev = [{"id": "a", "text": "a 1-for-20 reverse split", "expected": "20"},
               {"id": "b", "text": "a 1 for 10 split", "expected": "10", "forms": ["1 for 10"]},
               {"id": "c", "text": "no ratio here", "expected": "5"},
               {"id": "d", "text": "split of 1-for-8 approved", "expected": "4"},
               {"id": "e", "text": "nothing", "expected": None}]
        hold = [{"id": "h1", "text": "1-for-3 effective", "expected": "3"}]
        (d / "dev.jsonl").write_text("\ufeff" + "\n".join(json.dumps(c) for c in dev), encoding="utf-8")
        (d / "ho.jsonl").write_text("\n".join(json.dumps(c) for c in hold), encoding="utf-8")
        (d / "bad.jsonl").write_text(json.dumps(dev[0] | {"text": "other"}), encoding="utf-8")
        (d / "same.jsonl").write_text(json.dumps(dev[1] | {"id": "z"}), encoding="utf-8")
        pre = d / "PREREG.md"
        pre.write_text("bar: right >= 3\n", encoding="utf-8")

        try:
            do_score(d / "dev.jsonl", None, str(d / "v1.py") + ":extract", None, pre, False)
            check("score refuses before prereg lock", False)
        except Refused:
            check("score refuses before prereg lock", True)
        do_prereg(pre)
        r1 = do_score(d / "dev.jsonl", d / "ho.jsonl", str(d / "v1.py") + ":extract", None, pre, False)
        s = r1["sets"]["dev"]
        check("v1 tallies right 2 wrong 1 none 2", (s["right"], s["wrong"], s["none"]) == (2, 1, 2))
        tri = {r["id"]: r.get("triage") for r in s["rows"]}
        check("triage: b in text not extracted", tri["b"] == "in-text-not-extracted")
        check("triage: c absent", tri["c"] == "absent-from-text")
        check("triage: d key-suspect", tri["d"].startswith("key-suspect"))
        check("expected null + none = right", tri["e"] is None)
        lo, hi = wilson(2, 5)
        check("wilson(2,5) = 0.118-0.769", (round(lo, 3), round(hi, 3)) == (0.118, 0.769))
        check("holdout scored", r1["sets"]["holdout"]["right"] == 1)
        for f, label in (("bad.jsonl", "id"), ("same.jsonl", "text")):
            try:
                do_score(d / "dev.jsonl", d / f, str(d / "v1.py") + ":extract", None, pre, False)
                check(f"refuses holdout overlapping dev by {label}", False)
            except Refused:
                check(f"refuses holdout overlapping dev by {label}", True)
        r2 = do_score(d / "dev.jsonl", d / "ho.jsonl", str(d / "v2.py") + ":extract", None, pre, False)
        lines, reg = diff(r1, r2)
        check("diff flags planted regression on a", reg == 1 and any("dev a: REGRESSION" in l for l in lines))
        check("diff lists fix on b", any("dev b: FIXED" in l for l in lines))
        _, reg0 = diff(r1, r1)
        check("diff of identical results: 0 regressions", reg0 == 0)
        rc = do_score(d / "dev.jsonl", None, None, f'"{sys.executable}" -c "import sys;t=sys.stdin.read();'
                      f'print(20 if chr(50)+chr(48) in t else chr(32))"', None, True)
        check("--cmd extractor works (exploratory)", rc["sets"]["dev"]["rows"][0]["status"] == "right"
              and rc["exploratory"])
        pre.write_text("bar: right >= 1\n", encoding="utf-8")       # goalposts moved after the lock
        try:
            do_score(d / "dev.jsonl", None, str(d / "v1.py") + ":extract", None, pre, False)
            check("refuses a PREREG edited after lock", False)
        except Refused:
            check("refuses a PREREG edited after lock", True)
    print("SELFTEST", "PASSED" if ok else "FAILED")
    return ok


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(errors="replace")      # cp1252 console vs document text
    except (AttributeError, ValueError):
        pass
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    try:
        if argv[0] == "prereg":
            lock = do_prereg(Path(argv[1]))
            print(f"LOCKED {lock['file']} sha256 {lock['sha256'][:12]} at {lock['locked_utc']}")
            return 0
        if argv[0] == "score":
            res = do_score(Path(opt("--dev")), Path(opt("--holdout")) if opt("--holdout") else None,
                           opt("--call"), opt("--cmd"), Path(opt("--prereg")) if opt("--prereg") else None,
                           "--no-prereg" in argv)
            print("\n".join(summary(res)))
            if opt("--out"):
                Path(opt("--out")).write_text(json.dumps(res, indent=1), encoding="utf-8")
                print("wrote", opt("--out"))
            return 0
        if argv[0] == "diff":
            ld = lambda p: json.loads(Path(p).read_text(encoding="utf-8-sig"))  # noqa: E731
            lines, reg = diff(ld(argv[1]), ld(argv[2]))
            print("\n".join(lines))
            return 1 if reg else 0
    except Refused as e:
        print("REFUSED:", e)
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
