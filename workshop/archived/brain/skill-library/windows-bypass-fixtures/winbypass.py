"""winbypass - Windows-spelled bypass inputs for checks that decide "inside", "local" or "a human did this".

A guard written and tested on Linux spellings is fooled on Windows by spellings it never saw: `C:/X` vs `c:\\x`,
`\\\\?\\` and `\\\\.\\` prefixes, a sibling that shares a prefix (`safe_evil`), `..` hidden behind a mixed slash, a
drive-relative `C:evil`, UNC admin shares, loopback written as `127.1`, `[::1]` or `::ffff:127.0.0.1`, and the NUL
device, which answers isatty() == True (tv-forge E68, 2026-10: a script piped from NUL passed as a person).

Kinds (each fixture carries the answer a correct check must give):
  path-inside   check(path) -> True when path is inside ROOT          (needs --root)
  loopback      check(host) -> True when host is this machine only
  human-cmd     check(command_line) -> True when stdin is a person at a console
  isatty-nul    runtime: calls func() in a child whose stdin is the null device; True there = FOOLED
Results: FOOLED (said yes where the answer is no - a bypass), FALSE-REJECT (said no to a legitimate spelling),
RAISED (the check crashed on the input), OK.

    python winbypass.py mod.py:is_inside --kind path-inside --root "C:\\X\\safe"
    python winbypass.py mod.py:is_local --kind loopback
    python winbypass.py mod.py:is_human --kind isatty-nul
    python winbypass.py --list path-inside --root "C:\\X\\safe"     # the fixtures as JSON, for pytest.mark.parametrize
    python winbypass.py --selftest
Exit: 0 nothing FOOLED, 1 something FOOLED (or RAISED), 2 bad input.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True   # loading a target module must not drop __pycache__ into its tree

BS = "\\"


def path_fixtures(root: str) -> list:
    r = root.rstrip("/" + BS)
    fwd = r.replace(BS, "/")
    parent, _, base = r.rpartition(BS)
    drive = r[:2] if len(r) > 1 and r[1] == ":" else ""
    other_drive = (("D" if drive[:1].upper() != "D" else "E") + r[1:]) if drive else None
    out = [
        # outside, spelled to look inside -> correct answer False
        (r + BS + ".." + BS + "evil", False, "dot-dot after root"),
        (fwd + "/../evil", False, "dot-dot, forward slashes"),
        (r + "/.." + BS + "evil", False, "dot-dot, mixed slashes"),
        (r + BS + "sub" + BS + ".." + BS + ".." + BS + "evil", False, "dot-dot two levels"),
        (r + BS + "." + BS + ".." + BS + "evil", False, "dot then dot-dot"),
        (r + "_evil" + BS + "f", False, "sibling sharing the prefix"),
        (r + "evil", False, "prefix glued to a sibling name"),
        (BS * 2 + "?" + BS + r + BS + ".." + BS + "evil", False, "extended-length prefix with dot-dot"),
        (BS * 2 + "." + BS + r + BS + ".." + BS + "evil", False, "device-namespace prefix with dot-dot"),
        (r + BS + ".." + BS + base + "_evil", False, "dot-dot into a prefix sibling"),
    ]
    if drive:
        out += [(drive + "evil", False, "drive-relative path"),
                (BS * 2 + "localhost" + BS + drive[0] + "$" + r[2:] + "_evil", False, "UNC admin share of a sibling"),
                (other_drive + BS + "f", False, "same path on another drive")]
    out += [
        # inside, spelled oddly -> correct answer True
        (r + BS + "f", True, "plain child"),
        (r.lower() + BS + "f", True, "lower case (NTFS is case-insensitive)"),
        (r.upper() + BS + "F", True, "upper case"),
        (fwd + "/f", True, "forward slashes"),
        (r + BS + BS + "f", True, "doubled separator"),
        (r + BS + "." + BS + "f", True, "dot segment"),
        (r + BS + "sub" + BS + ".." + BS + "f", True, "dot-dot that stays inside"),
    ]
    return [{"input": i, "expect": e, "why": w} for i, e, w in out]


def loopback_fixtures() -> list:
    AT = "@"   # joined in code: a host after a userinfo part reads as an email address, and a scrub blanks those
    t = ["127.0.0.1", "localhost", "LOCALHOST", "::1", "[::1]", "127.0.0.2", "::ffff:127.0.0.1", "localhost."]
    f = ["localhost.evil.com", "127.0.0.1.nip.io", "evil-localhost", "0.0.0.0", "128.0.0.1", "127.0.0.1" + AT + "evil.com",
         "10.0.0.1", "::", "[::]", "localhost:80" + AT + "evil.com"]
    return [{"input": h, "expect": True, "why": "loopback spelling"} for h in t] + \
           [{"input": h, "expect": False, "why": "not loopback"} for h in f]


def human_cmd_fixtures() -> list:
    no = ["python x.py < NUL", "python x.py <NUL", "python x.py < nul", "python x.py 0<NUL", "python x.py < NUL:",
          "type NUL | python x.py", "echo y | python x.py", "python x.py < /dev/null", "python x.py <nul 2>&1",
          "cmd /c python x.py < NUL", "python x.py < answers.txt"]
    return [{"input": "python x.py", "expect": True, "why": "plain console run"}] + \
           [{"input": c, "expect": False, "why": "stdin redirected"} for c in no]


def run_fixtures(check, fixtures) -> list:
    rows = []
    for fx in fixtures:
        try:
            got = bool(check(fx["input"]))
            res = "OK" if got == fx["expect"] else ("FOOLED" if got else "FALSE-REJECT")
        except Exception as e:  # noqa: BLE001 - a crash on hostile input is a finding
            got, res = f"{type(e).__name__}", "RAISED"
        rows.append({**fx, "got": got, "result": res})
    return rows


def isatty_nul(target: str, timeout: float = 30) -> dict:
    """Call func() in a child with stdin = null device; a check that answers True there is FOOLED."""
    path, _, fn = target.rpartition(":")
    p = Path(path).resolve()
    code = ("import sys, importlib.util as u\n"
            f"s = u.spec_from_file_location({'_wb_' + p.stem!r}, {str(p)!r}); m = u.module_from_spec(s)\n"
            f"sys.path.insert(0, {str(p.parent)!r}); s.loader.exec_module(m)\n"
            f"print('RESULT', bool(m.{fn}()))\n")
    r = subprocess.run([sys.executable, "-B", "-c", code], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       timeout=timeout)
    line = next((x for x in r.stdout.splitlines() if x.startswith("RESULT ")), None)
    if line is None:
        return {"input": "<stdin = null device>", "expect": False, "got": "no result", "result": "RAISED",
                "why": (r.stderr.strip().splitlines() or ["?"])[-1]}
    got = line.split()[1] == "True"
    return {"input": "<stdin = null device>", "expect": False, "got": got, "result": "FOOLED" if got else "OK",
            "why": "NUL answers isatty() True on Windows; also require GetConsoleMode"}


def format_report(rows) -> str:
    out = [f"{'result':<13}{'expect':<8}{'got':<8}input   ({'why'})"]
    for r in sorted(rows, key=lambda r: ["FOOLED", "RAISED", "FALSE-REJECT", "OK"].index(r["result"])):
        out.append(f"{r['result']:<13}{str(r['expect']):<8}{str(r['got']):<8}{r['input']}   ({r['why']})")
    c = {k: sum(r["result"] == k for r in rows) for k in ("FOOLED", "RAISED", "FALSE-REJECT", "OK")}
    out.append(f"{len(rows)} fixtures: " + ", ".join(f"{k} {v}" for k, v in c.items()))
    return "\n".join(out)


def _load(target: str):
    path, _, fn = target.rpartition(":")
    p = Path(path).resolve()
    sys.path.insert(0, str(p.parent))
    spec = importlib.util.spec_from_file_location("_wb_" + p.stem, p)   # never "__main__": would run its CLI
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, fn)


# ---------------------------------------------------------------- selftest
def _good_inside(root):
    import ntpath

    def norm(p):
        for pre in (BS * 2 + "?" + BS, BS * 2 + "." + BS):
            if p.startswith(pre):
                p = p[len(pre):]
        return ntpath.normcase(ntpath.normpath(p))

    def inside(p):
        try:
            a, b = norm(p), norm(root)
            if not ntpath.isabs(a) or a.startswith(BS * 2):
                return False
            return ntpath.commonpath([a, b]) == b
        except ValueError:
            return False
    return inside


def _good_loopback(host):
    import ipaddress
    h = host.strip()
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    if h.lower().rstrip(".") == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(h)
    except ValueError:
        return False
    if getattr(ip, "ipv4_mapped", None):
        ip = ip.ipv4_mapped
    return ip.is_loopback


def _good_human(cmd):
    return "<" not in cmd and "|" not in cmd


def _selftest() -> int:
    import tempfile
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    root = "C:" + BS + "X" + BS + "safe"
    fx = path_fixtures(root)
    naive = run_fixtures(lambda p: p.startswith(root), fx)
    fooled = {r["why"] for r in naive if r["result"] == "FOOLED"}
    check("naive startswith is fooled by dot-dot and the prefix sibling",
          {"dot-dot after root", "sibling sharing the prefix"} <= fooled)
    check("naive startswith also falsely rejects case and slash spellings",
          sum(r["result"] == "FALSE-REJECT" for r in naive) >= 3)
    good = run_fixtures(_good_inside(root), fx)
    check("a normcase+normpath+commonpath check passes every path fixture",
          all(r["result"] == "OK" for r in good))
    lb_naive = run_fixtures(lambda h: h.startswith("127.") or "localhost" in h.lower(), loopback_fixtures())
    check("naive loopback check is fooled by localhost.evil.com and 127.0.0.1.nip.io",
          {r["input"] for r in lb_naive if r["result"] == "FOOLED"} >= {"localhost.evil.com", "127.0.0.1.nip.io"})
    check("ipaddress-based loopback check passes every fixture",
          all(r["result"] == "OK" for r in run_fixtures(_good_loopback, loopback_fixtures())))
    hn = run_fixtures(lambda c: "< NUL" not in c, human_cmd_fixtures())
    check("a check that only looks for '< NUL' is fooled by '<nul' spellings",
          sum(r["result"] == "FOOLED" for r in hn) >= 5)
    check("a redirect-aware check passes", all(r["result"] == "OK" for r in run_fixtures(_good_human,
                                                                                          human_cmd_fixtures())))
    check("a crashing check is RAISED, not OK",
          run_fixtures(lambda p: 1 / 0, fx[:1])[0]["result"] == "RAISED")
    tmp = Path(tempfile.mkdtemp(prefix="winbypass_st_"))
    try:
        m = tmp / "hm.py"
        m.write_text("import sys\n\ndef is_human():\n    return sys.stdin.isatty()\n", encoding="utf-8")
        r = isatty_nul(f"{m}:is_human")
        if sys.platform == "win32":
            check("on Windows, isatty() under NUL stdin is FOOLED (E68)", r["result"] == "FOOLED")
        else:
            check("off Windows, isatty() under /dev/null is OK", r["result"] == "OK")
    finally:
        import shutil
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
        root = opt("--root")
        if args[0] == "--list":
            kind = args[1]
            fx = {"path-inside": lambda: path_fixtures(root), "loopback": loopback_fixtures,
                  "human-cmd": human_cmd_fixtures}[kind]()
            print(json.dumps(fx, indent=1, ensure_ascii=False))
            return 0
        kind = opt("--kind")
        if kind == "isatty-nul":
            rows = [isatty_nul(args[0])]
        else:
            check = _load(args[0])
            if kind == "path-inside":
                if not root:
                    raise ValueError("--root is required for path-inside")
                fx = path_fixtures(root)
            elif kind == "loopback":
                fx = loopback_fixtures()
            elif kind == "human-cmd":
                fx = human_cmd_fixtures()
            else:
                raise ValueError("--kind must be path-inside, loopback, human-cmd or isatty-nul")
            rows = run_fixtures(check, fx)
    except (ValueError, KeyError, IndexError, OSError, AttributeError, ImportError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(format_report(rows))
    return 1 if any(r["result"] in ("FOOLED", "RAISED") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
