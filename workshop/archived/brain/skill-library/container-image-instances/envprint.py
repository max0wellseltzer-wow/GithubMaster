"""container-image-instances: an environment fingerprint ("image") and a diff between two of them - no containers.

python envprint.py capture [--files PATH ...] [--no-packages]     > env_A.json
python envprint.py diff env_A.json env_B.json [--json]
python envprint.py --selftest

capture records: Python version and implementation, platform (system, release, machine), byte order, float
epsilon and max, hash randomisation, sys.flags, filesystem and preferred encodings, time zone name, installed
distributions with versions (importlib.metadata), the NAMES of environment variables (never their values), and
sha256 of every file under each --files path (CRLF folded to LF for text). Read-only; prints JSON.

diff classes each difference:
  CRITICAL  python major.minor, implementation, platform system/machine, a package version changed or removed,
            a tracked file's hash changed or the file is gone, float/byteorder/encoding changed
  MINOR     python micro, platform release, package added, env-var name added/removed, flags, time zone
Verdict IDENTICAL (exit 0) / COMPATIBLE (only MINOR, exit 1) / DRIFTED (any CRITICAL, exit 2).
"""
import argparse, hashlib, json, locale, os, platform, sys, tempfile, time
from pathlib import Path


def fhash(p):
    b = p.read_bytes()
    if b"\0" not in b:
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def file_hashes(paths):
    out = {}
    for root in paths or []:
        r = Path(root)
        items = [r] if r.is_file() else sorted(x for x in r.rglob("*") if x.is_file() and "__pycache__" not in x.parts)
        for p in items:
            out[p.as_posix() if r.is_file() else f"{r.as_posix()}/{p.relative_to(r).as_posix()}"] = fhash(p)
    return out


def packages():
    try:
        from importlib import metadata
    except ImportError:
        return {}
    out = {}
    for d in metadata.distributions():
        n = (d.metadata.get("Name") or "").lower()
        if n:
            out[n] = d.version
    return dict(sorted(out.items()))


def capture(files=None, with_packages=True):
    return {"envprint": 1,
            "python": {"version": platform.python_version(), "implementation": platform.python_implementation()},
            "platform": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
            "numeric": {"byteorder": sys.byteorder, "float_epsilon": repr(sys.float_info.epsilon), "float_max": repr(sys.float_info.max)},
            "encoding": {"filesystem": sys.getfilesystemencoding(), "preferred": locale.getpreferredencoding(False)},
            "hash_seed_set": "PYTHONHASHSEED" in os.environ, "flags": str(sys.flags), "tz": list(time.tzname),
            "packages": packages() if with_packages else {}, "env_names": sorted(os.environ),
            "files": file_hashes(files)}


def diff(a, b):
    out = []

    def add(cls, what, x, y):
        out.append((cls, what, x, y))

    pa, pb = a["python"]["version"].split("."), b["python"]["version"].split(".")
    if pa[:2] != pb[:2]:
        add("CRITICAL", "python major.minor", a["python"]["version"], b["python"]["version"])
    elif pa != pb:
        add("MINOR", "python micro", a["python"]["version"], b["python"]["version"])
    for k in ("implementation",):
        if a["python"][k] != b["python"][k]:
            add("CRITICAL", "python " + k, a["python"][k], b["python"][k])
    for k in ("system", "machine"):
        if a["platform"][k] != b["platform"][k]:
            add("CRITICAL", "platform " + k, a["platform"][k], b["platform"][k])
    if a["platform"]["release"] != b["platform"]["release"]:
        add("MINOR", "platform release", a["platform"]["release"], b["platform"]["release"])
    for sect in ("numeric", "encoding"):
        for k in sorted(set(a[sect]) | set(b[sect])):
            if a[sect].get(k) != b[sect].get(k):
                add("CRITICAL", f"{sect} {k}", a[sect].get(k), b[sect].get(k))
    for k in ("hash_seed_set", "flags", "tz"):
        if a.get(k) != b.get(k):
            add("MINOR", k, a.get(k), b.get(k))
    A, B = a.get("packages", {}), b.get("packages", {})
    for n in sorted(set(A) | set(B)):
        if n not in B:
            add("CRITICAL", f"package {n} removed", A[n], None)
        elif n not in A:
            add("MINOR", f"package {n} added", None, B[n])
        elif A[n] != B[n]:
            add("CRITICAL", f"package {n} version", A[n], B[n])
    ea, eb = set(a.get("env_names", [])), set(b.get("env_names", []))
    for n in sorted(ea ^ eb):
        add("MINOR", f"env var name {'removed' if n in ea else 'added'}: {n}", None, None)
    FA, FB = a.get("files", {}), b.get("files", {})
    for n in sorted(set(FA) | set(FB)):
        if n not in FB:
            add("CRITICAL", f"file gone {n}", FA[n][:12], None)
        elif n not in FA:
            add("MINOR", f"file added {n}", None, FB[n][:12])
        elif FA[n] != FB[n]:
            add("CRITICAL", f"file changed {n}", FA[n][:12], FB[n][:12])
    cls = {c for c, _, _, _ in out}
    return out, "DRIFTED" if "CRITICAL" in cls else "COMPATIBLE" if out else "IDENTICAL"


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "cfg.txt").write_bytes(b"lookback=20\n")
        a = capture([d], with_packages=False)
        a["packages"] = {"numpy": "1.26.4", "pandas": "2.2.2"}
        ck("capture holds env var NAMES only, no values", isinstance(a["env_names"], list) and all(isinstance(x, str) for x in a["env_names"])
           and not any(os.environ[n] in a["env_names"] for n in list(os.environ)[:20] if len(os.environ[n]) > 12))
        b = json.loads(json.dumps(a))
        ck("same capture is IDENTICAL", diff(a, b)[1] == "IDENTICAL")
        (d / "cfg.txt").write_bytes(b"lookback=20\r\n")
        ck("CRLF-only file change stays IDENTICAL", diff(a, capture([d], False) | {"packages": a["packages"]})[1] == "IDENTICAL")
        b["packages"]["scipy"] = "1.13.0"
        ck("added package is COMPATIBLE", diff(a, b)[1] == "COMPATIBLE")
        b["packages"]["pandas"] = "2.1.0"
        out, v = diff(a, b)
        ck("changed package version is DRIFTED", v == "DRIFTED" and any("pandas" in w for _, w, _, _ in out))
        c = json.loads(json.dumps(a))
        c["python"]["version"] = "3.12.1" if not a["python"]["version"].startswith("3.12") else "3.11.9"
        ck("python minor change is CRITICAL", diff(a, c)[1] == "DRIFTED")
        (d / "cfg.txt").write_bytes(b"lookback=50\n")
        ck("edited tracked file is DRIFTED", diff(a, capture([d], False) | {"packages": a["packages"]})[1] == "DRIFTED")
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["capture", "diff"])
    ap.add_argument("prints", nargs="*")
    ap.add_argument("--files", nargs="*", default=[])
    ap.add_argument("--no-packages", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if a.cmd == "capture":
        print(json.dumps(capture(a.files, not a.no_packages), indent=1))
        return 0
    if a.cmd == "diff" and len(a.prints) == 2:
        A, B = (json.loads(Path(p).read_text(encoding="utf-8")) for p in a.prints)
        out, v = diff(A, B)
        if a.json:
            print(json.dumps({"verdict": v, "diffs": out}, indent=1))
        else:
            for c, w, x, y in out:
                print(f"  {c:<8} {w}" + (f": {x} -> {y}" if x is not None or y is not None else ""))
            print(f"VERDICT {v}")
        return {"IDENTICAL": 0, "COMPATIBLE": 1, "DRIFTED": 2}[v]
    ap.error("use capture or diff A.json B.json")


if __name__ == "__main__":
    sys.exit(main())
