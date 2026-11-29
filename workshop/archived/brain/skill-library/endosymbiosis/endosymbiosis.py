"""endosymbiosis: provenance + version pin + three-way divergence for vendored code.

python endosymbiosis.py manifest VENDORED_DIR --source URL_OR_PATH --version V   > PIN.json
python endosymbiosis.py check VENDORED_DIR PIN.json [--upstream UPSTREAM_DIR] [--json]
python endosymbiosis.py --selftest

Text files hash with CRLF folded to LF; __pycache__ and *.pyc are ignored. Read-only: it prints, never writes.
Per file: PRISTINE, LOCAL-EDIT, UPSTREAM-MOVED, CONFLICT, CONVERGED, LOCAL-ADDED, UPSTREAM-ADDED,
LOCAL-MISSING, UPSTREAM-DROPPED. Verdict CLEAN (exit 0) / DRIFTED (1) / CONFLICT (2).
"""
import argparse, hashlib, json, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

SKIP_DIRS = {"__pycache__", ".git"}


def fhash(p):
    b = Path(p).read_bytes()
    if b"\0" not in b:
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def tree(d):
    d = Path(d)
    out = {}
    if not d.is_dir():
        return out
    for p in sorted(d.rglob("*")):
        if p.is_file() and not (set(p.relative_to(d).parts) & SKIP_DIRS) and p.suffix != ".pyc":
            out[p.relative_to(d).as_posix()] = fhash(p)
    return out


def manifest(d, source, version):
    return {"endosymbiont": 1, "source": source, "version": version,
            "pinned_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "files": tree(d)}


def classify(pin, local, up=None):
    rows = []
    names = sorted(set(pin) | set(local) | (set(up) if up is not None else set()))
    for n in names:
        p, l, u = pin.get(n), local.get(n), (up.get(n) if up is not None else None)
        if p is None:
            if l is not None and (up is None or u is None):
                s = "LOCAL-ADDED"
            elif l is None:
                s = "UPSTREAM-ADDED"
            else:
                s = "CONVERGED" if l == u else "CONFLICT"
        elif l is None:
            s = "LOCAL-MISSING"
        elif up is not None and u is None:
            s = "UPSTREAM-DROPPED" if l == p else "CONFLICT"
        else:
            lc = l != p
            uc = up is not None and u != p
            s = ("CONVERGED" if l == u else "CONFLICT") if lc and uc else \
                "LOCAL-EDIT" if lc else "UPSTREAM-MOVED" if uc else "PRISTINE"
        rows.append((n, s))
    states = {s for _, s in rows}
    verdict = "CONFLICT" if "CONFLICT" in states else "CLEAN" if states <= {"PRISTINE"} else "DRIFTED"
    return rows, verdict


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        v, u = Path(td) / "vendored", Path(td) / "upstream"
        for d in (v, u):
            (d / "pkg").mkdir(parents=True)
            (d / "pkg" / "a.py").write_bytes(b"A = 1\n")
            (d / "pkg" / "b.py").write_bytes(b"B = 1\n")
            (d / "pkg" / "c.py").write_bytes(b"C = 1\n")
            (d / "pkg" / "d.py").write_bytes(b"D = 1\n")
        pin = manifest(v, "https://example.invalid/lib", "1.2.3")
        check("clean tree is CLEAN", classify(pin["files"], tree(v), tree(u))[1] == "CLEAN")
        (v / "pkg" / "a.py").write_bytes(b"A = 1\r\n")                     # CRLF only
        check("CRLF-only change stays PRISTINE", dict(classify(pin["files"], tree(v))[0])["pkg/a.py"] == "PRISTINE")
        (v / "pkg" / "b.py").write_bytes(b"B = 2\n")                       # host edit
        (u / "pkg" / "c.py").write_bytes(b"C = 2\n")                       # upstream moved
        (v / "pkg" / "d.py").write_bytes(b"D = 3\n")
        (u / "pkg" / "d.py").write_bytes(b"D = 4\n")                       # both, differently
        (u / "pkg" / "e.py").write_bytes(b"E = 1\n")
        (v / "pkg" / "__pycache__").mkdir()
        (v / "pkg" / "__pycache__" / "x.pyc").write_bytes(b"junk")
        rows, verdict = classify(pin["files"], tree(v), tree(u))
        r = dict(rows)
        check("host edit is LOCAL-EDIT", r["pkg/b.py"] == "LOCAL-EDIT")
        check("upstream change is UPSTREAM-MOVED", r["pkg/c.py"] == "UPSTREAM-MOVED")
        check("both changed differently is CONFLICT", r["pkg/d.py"] == "CONFLICT" and verdict == "CONFLICT")
        check("new upstream file is UPSTREAM-ADDED", r["pkg/e.py"] == "UPSTREAM-ADDED")
        check("pycache ignored", not any("__pycache__" in n for n in r))
        (u / "pkg" / "d.py").write_bytes(b"D = 3\n")
        check("both changed the same way is CONVERGED", dict(classify(pin["files"], tree(v), tree(u))[0])["pkg/d.py"] == "CONVERGED")
        (v / "pkg" / "a.py").unlink()
        check("deleted vendored file is LOCAL-MISSING", dict(classify(pin["files"], tree(v))[0])["pkg/a.py"] == "LOCAL-MISSING")
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["manifest", "check"])
    ap.add_argument("dir", nargs="?")
    ap.add_argument("pin", nargs="?")
    ap.add_argument("--source", default="")
    ap.add_argument("--version", default="")
    ap.add_argument("--upstream")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if a.cmd == "manifest" and a.dir:
        print(json.dumps(manifest(a.dir, a.source, a.version), indent=1))
        return 0
    if a.cmd == "check" and a.dir and a.pin:
        pin = json.loads(Path(a.pin).read_text(encoding="utf-8"))
        rows, verdict = classify(pin["files"], tree(a.dir), tree(a.upstream) if a.upstream else None)
        if a.json:
            print(json.dumps({"verdict": verdict, "files": dict(rows)}, indent=1))
        else:
            print(f"pinned {pin.get('source')} @ {pin.get('version')} on {pin.get('pinned_utc')}")
            for n, s in rows:
                if s != "PRISTINE":
                    print(f"  {s:<16} {n}")
            print(f"{sum(s == 'PRISTINE' for _, s in rows)} pristine of {len(rows)}; VERDICT {verdict}")
        return {"CLEAN": 0, "DRIFTED": 1, "CONFLICT": 2}[verdict]
    ap.error("use manifest DIR or check DIR PIN.json")


if __name__ == "__main__":
    sys.exit(main())
