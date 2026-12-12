"""source_add - helper for the harvest-source-add recipe (a new data source in C:\\Autotrade\\tv-harvest).

    python source_add.py --status NAME [--root C:\\Autotrade\\tv-harvest] [--names KEY_ENV_NAME,...]
        read-only: one line per recipe step - module, tests, fixtures, key-not-in-fixtures, sources.toml entry,
        tests.json ids, pushed + root pointer, data\\pools\\NAME, scheduled task + last result, D row - each
        OK / MISSING / WARN with its evidence. Exit 1 when a step is MISSING.
    python source_add.py scan FOLDER --names ALPHAVANTAGE_API_KEY[,...]
        is any named key's real VALUE inside any file? Values come from the process or the registry
        (keys-in-process get_value) and are never printed; only names and file names are.
    python source_add.py stanza NAME [--root ...]
        print the sources.toml [[source]] stanza to fill in, and the tests.json entries for every test function in
        tests/test_NAME.py that tests.json does not have yet. Prints only; write them with tests-json-registrar.
    python source_add.py --selftest

NAME is the module name (harvest/NAME.py, data\\pools\\NAME). Source ids NAME or NAME_* count as its stanzas.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "api-probe"))
sys.path.insert(0, str(SK / "keys-in-process" / "scripts"))
from probe_record import key_values_in, scan_secrets   # noqa: E402
from key_inventory import get_value                     # noqa: E402

try:
    import tomllib
except ImportError:            # Python < 3.11
    tomllib = None

ROOT = Path(r"C:\Autotrade\tv-harvest")
FIELDS = ["id", "categories", "access", "limits", "available_time", "terms_url", "terms_checked", "enabled",
          "max_ruling"]
FIXTURE_RX = re.compile(r"[\"']([\w.\-]+\.(?:json|csv|xml|xlsx|bin|txt|html|zip|gz))[\"']")


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 99, str(e)
    return p.returncode, p.stdout.decode("utf-8", "replace")


# ----------------------------------------------------------------- scan
def scan(folder, names, getter=get_value):
    """(hits, unchecked, shape_hits): hits = [(file, NAME)] whose value is inside; unchecked = names with no value or
    too short to check; shape_hits = [(file, label)] from api-probe's shape scan."""
    values = {}
    unchecked = []
    for n in names:
        v = getter(n)
        if not v or len(v) < 8:
            unchecked.append(n)
        else:
            values[n] = v
    hits, shapes = [], []
    for p in sorted(Path(folder).rglob("*")):
        if not p.is_file():
            continue
        b = p.read_bytes()
        hits.extend((p.name, n) for n in key_values_in(b, values))
        shapes.extend((p.name, lab) for lab, _ in scan_secrets(b.decode("utf-8", "replace")))
    values.clear()
    return hits, unchecked, shapes


# ----------------------------------------------------------------- reading the repo
def test_functions(root, name):
    t = Path(root) / "tests" / f"test_{name}.py"
    if not t.exists():
        return None
    return re.findall(r"^def (test_\w+)", t.read_text(encoding="utf-8-sig"), re.M)


def source_stanzas(root, name):
    p = Path(root) / "sources.toml"
    if not p.exists():
        return None
    text = p.read_text(encoding="utf-8-sig")
    if tomllib is not None:
        srcs = tomllib.loads(text).get("source", [])
    else:
        srcs = [{"id": i} for i in re.findall(r'^id = "([^"]+)"', text, re.M)]
    return [s for s in srcs if s.get("id") == name or str(s.get("id", "")).startswith(name + "_")]


def registered(root, name):
    p = Path(root) / "tests.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8-sig"))
    return {c.get("test", "") for c in d.get("checks", [])}


def is_registered(have, name, fn):
    """fn counts as registered when tests.json has it plain or as parametrized ids fn[...] (found 2026-10-24 on
    etf_holdings: 4 ids test_wrong_or_broken_files...[wrong-ishares-fund] etc.)."""
    base = f"tests/test_{name}.py::{fn}"
    return base in have or any(h.startswith(base + "[") for h in have)


def stanza_text(name):
    return f"""[[source]]
id = "{name}"
categories = ["<what it gives: e.g. etf_holdings, earnings_calendar>"]
access = "<endpoint or file URL, key NAME if any (never the value); loader harvest/{name}.py>"
limits = "<probed limits with date (api-probe); who shares the daily ledger; or UNVERIFIED: none stated>"
available_time = "<when a value becomes known, or NULL: why, and what event_time/known_time mean here>"
terms_url = "<the provider's terms page (terms-reader)>"
terms_checked = "<YYYY-MM-DD>"
enabled = false   # true only with a max_ruling
max_ruling = "<Dnnn and Max's words, e.g. D184 (2026-10-22)>"
"""


def tests_json_entries(root, name):
    fns = test_functions(root, name) or []
    have = registered(root, name) or set()
    return [{"id": f, "test": f"tests/test_{name}.py::{f}", "status": "passing"}
            for f in fns if not is_registered(have, name, f)]


# ----------------------------------------------------------------- status
def status(name, root=ROOT, names=(), runner=run, getter=get_value, autotrade=None, jobs=None):
    root = Path(root)
    autotrade = Path(autotrade) if autotrade else root.parent
    jobs = Path(jobs) if jobs else autotrade / "data" / "jobs"
    rows = []
    add = lambda verdict, step, ev: rows.append((verdict, step, ev))

    mod = root / "harvest" / f"{name}.py"
    add("OK" if mod.exists() else "MISSING", "module", str(mod.relative_to(root)) + ("" if mod.exists() else " not found"))

    fns = test_functions(root, name)
    add("OK" if fns else "MISSING", "tests", f"tests/test_{name}.py: {len(fns)} test functions" if fns
        else f"tests/test_{name}.py missing or has no test functions")

    fixdir = root / "tests" / "fixtures"
    refs = sorted(set(FIXTURE_RX.findall((root / "tests" / f"test_{name}.py").read_text(encoding="utf-8-sig")))) if fns else []
    refs = [r for r in refs if not r.startswith(("budget", "ledger"))]
    missing = [r for r in refs if not (fixdir / r).exists()]
    prefixed = sorted(p.name for p in fixdir.glob(f"{name.split('_')[0]}*")) if fixdir.exists() else []
    if missing:
        add("MISSING", "fixtures", f"named in the test but absent: {', '.join(missing)}")
    elif refs or prefixed:
        add("OK", "fixtures", f"{len(refs)} named literally in the test, all present; {len(prefixed)} files start "
            f"with '{name.split('_')[0]}'")
    else:
        add("WARN", "fixtures", "the test names no fixture file literally; check it reads one")

    if names:
        used = [fixdir / r for r in refs if (fixdir / r).exists()] + [fixdir / p for p in prefixed]
        with tempfile.TemporaryDirectory() as td:
            for p in set(used):
                (Path(td) / p.name).write_bytes(p.read_bytes())
            hits, unchecked, shapes = scan(td, names, getter)
        if hits:
            add("MISSING", "key not in fixtures", "KEY VALUE FOUND: " + ", ".join(f"{n} in {f}" for f, n in hits))
        else:
            add("WARN" if unchecked or shapes else "OK", "key not in fixtures",
                f"{len(set(used))} fixture files, value of {len(names) - len(unchecked)} key(s) not inside"
                + (f"; not checkable (unset/short): {', '.join(unchecked)}" if unchecked else "")
                + (f"; secret SHAPES: {shapes[:3]}" if shapes else ""))
    else:
        add("WARN", "key not in fixtures", "not checked: pass --names KEY_ENV_NAME (or say the source has no key)")

    st = source_stanzas(root, name)
    if not st:
        add("MISSING", "sources.toml", f'no [[source]] with id "{name}" or "{name}_*"')
    else:
        gaps = {s.get("id"): [f for f in FIELDS if f not in s] for s in st}
        bad = {k: v for k, v in gaps.items() if v}
        off = [s.get("id") for s in st if s.get("enabled") is not True]
        verdict = "MISSING" if bad else ("WARN" if off else "OK")
        add(verdict, "sources.toml", f"{', '.join(str(s.get('id')) for s in st)}"
            + (f"; fields missing {bad}" if bad else "; all recipe fields present")
            + (f"; enabled = false: {off}" if off else ""))

    have = registered(root, name)
    if fns is not None and have is not None:
        miss = [f for f in fns if not is_registered(have, name, f)]
        add("MISSING" if miss else "OK", "tests.json", f"{len(fns) - len(miss)}/{len(fns)} test functions registered"
            + (f"; missing {miss[:4]}" if miss else ""))
    else:
        add("MISSING", "tests.json", "tests.json or the test file is missing")

    rc, head = runner(["git", "-C", str(root), "log", "-1", "--format=%h", "origin/master", "--", f"harvest/{name}.py"])
    if rc == 0 and head.strip():
        sha = head.strip()
        rc2, ptr = runner(["git", "-C", str(autotrade), "ls-tree", "HEAD", root.name])
        p = ptr.split()[2] if rc2 == 0 and len(ptr.split()) >= 3 else ""
        rc3, _ = runner(["git", "-C", str(root), "merge-base", "--is-ancestor", sha, p]) if p else (1, "")
        add("OK" if rc3 == 0 else "WARN", "pushed + root pointer",
            f"origin/master {sha} has the module; root pointer {p[:7] or '?'} "
            + ("contains it" if rc3 == 0 else "does NOT contain it yet (bump: git update-index --cacheinfo)"))
    else:
        add("MISSING", "pushed + root pointer", f"harvest/{name}.py not on origin/master (or not a git repo)")

    pool = autotrade / "data" / "pools" / name
    files = [p for p in pool.rglob("*") if p.is_file()] if pool.exists() else []
    if files:
        import datetime as _dt
        newest = max(p.stat().st_mtime for p in files)
        add("OK", "data pool", f"data\\pools\\{name}: {len(files)} files, newest "
            f"{_dt.datetime.fromtimestamp(newest).strftime('%Y-%m-%d %H:%M')}")
    else:
        add("MISSING", "data pool", f"data\\pools\\{name} missing or empty (no real run yet)")

    cmds = [p for p in jobs.glob("*.cmd") if re.search(rf"harvest\.{re.escape(name)}\b", p.read_text(encoding="utf-8", errors="replace"))] \
        if jobs.exists() else []
    if not cmds:
        add("MISSING", "scheduled task", f"no data\\jobs\\*.cmd runs harvest.{name} (task-register new)")
    for c in cmds:
        rc, out = runner(["schtasks", "/query", "/tn", f"\\Autotrade\\{c.stem}", "/fo", "list", "/v"])
        info = {}
        for line in out.splitlines():
            k, _, v = line.partition(":")
            info.setdefault(k.strip(), v.strip())
        if rc != 0:
            add("MISSING", "scheduled task", f"{c.name} exists but task \\Autotrade\\{c.stem} is not registered")
        else:
            res = info.get("Last Result", "?")
            add("OK" if res == "0" else "WARN", "scheduled task", f"\\Autotrade\\{c.stem}: {info.get('Status')}, last run "
                f"{info.get('Last Run Time')}, Last Result {res}, next {info.get('Next Run Time')}")

    dec = autotrade / "DECISIONS.md"
    cited = sorted({d for s in (st or []) for d in re.findall(r"\bD(\d{2,3})\b", json.dumps(s))}, key=int)
    if dec.exists():
        text = dec.read_text(encoding="utf-8-sig")
        found = [f"D{d}" for d in cited if re.search(rf"^\|\s*D{d}\s*\|", text, re.M)]
        loose = re.compile(r"[\s_-]?".join(map(re.escape, name.split("_"))), re.I)
        rows_named = [m.group(1) for m in re.finditer(r"^\|\s*(D\d+)\s*\|(.*)$", text, re.M) if loose.search(m.group(2))]
        if found:
            add("OK", "D row", f"sources.toml cites {', '.join('D' + d for d in cited)}; rows present: {', '.join(found)}")
        elif rows_named:
            add("WARN", "D row", f"no D cited in sources.toml; rows naming '{name}': {', '.join(rows_named[-3:])}")
        else:
            add("MISSING", "D row", "no D row cited or naming the source (record-row-append)")
    else:
        add("MISSING", "D row", f"{dec} not found")
    return rows


def format_rows(name, rows):
    w = max(len(r[1]) for r in rows)
    out = [f"{v:<8} {s:<{w}}  {e}" for v, s, e in rows]
    n_miss = sum(r[0] == "MISSING" for r in rows)
    out.append(f"{name}: {sum(r[0] == 'OK' for r in rows)} OK, {sum(r[0] == 'WARN' for r in rows)} WARN, {n_miss} MISSING")
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    names = [n.strip() for n in (opt("--names") or "").split(",") if n.strip()]
    root = Path(opt("--root", str(ROOT)))
    if argv[0] == "--status":
        rows = status(argv[1], root, names)
        print("\n".join(format_rows(argv[1], rows)))
        return 1 if any(r[0] == "MISSING" for r in rows) else 0
    if argv[0] == "scan":
        if not names:
            print("scan needs --names KEY_ENV_NAME[,...]")
            return 2
        hits, unchecked, shapes = scan(argv[1], names)
        n = sum(1 for p in Path(argv[1]).rglob("*") if p.is_file())
        for f, k in hits:
            print(f"KEY VALUE FOUND  {k} in {f}")
        for f, lab in shapes:
            print(f"SHAPE  {lab} in {f}")
        if unchecked:
            print(f"not checkable (unset or < 8 characters): {', '.join(unchecked)}")
        print(f"{'LEAK' if hits else 'CLEAN'}: {n} files, {len(names) - len(unchecked)} key value(s) compared (values never printed)")
        return 1 if hits or unchecked else 0
    if argv[0] == "stanza":
        print(stanza_text(argv[1]))
        print("tests.json entries not registered yet (add with tests-json-registrar, not a reg_*.py):")
        print(json.dumps(tests_json_entries(root, argv[1]), indent=2))
        return 0
    print(__doc__)
    return 2


# ----------------------------------------------------------------- selftest (temp tree, fake runner)
def _selftest():
    import secrets
    ok = {}
    key = secrets.token_hex(8)                                       # runtime-only fake key
    getter = lambda n: key if n == "FAKE_API_KEY" else None
    with tempfile.TemporaryDirectory() as td:
        at = Path(td) / "Autotrade"
        r = at / "tv-harvest"
        (r / "harvest").mkdir(parents=True)
        (r / "tests" / "fixtures").mkdir(parents=True)
        (r / "harvest" / "demo.py").write_text("x = 1\n", encoding="utf-8")
        (r / "tests" / "test_demo.py").write_text(
            'FIX = "fixtures"\nA = "demo_quotes_2026-10-24.json"\n\ndef test_parses():\n    pass\n\n'
            'def test_refuses_html():\n    pass\n', encoding="utf-8")
        (r / "tests" / "fixtures" / "demo_quotes_2026-10-24.json").write_text('{"q": 1}', encoding="utf-8")
        (r / "sources.toml").write_text(
            '[[source]]\nid = "demo_fundamentals"\ncategories = ["x"]\naccess = "a"\nlimits = "l"\n'
            'available_time = "NULL"\nterms_url = "u"\nterms_checked = "2026-10-24"\nenabled = true\n'
            'max_ruling = "D999 (2026-10-24)"\n', encoding="utf-8")
        tj = {"note": "", "checks": [{"id": "test_parses", "test": "tests/test_demo.py::test_parses", "status": "passing"},
                                     {"id": "test_refuses_html", "test": "tests/test_demo.py::test_refuses_html",
                                      "status": "passing"}]}
        (r / "tests.json").write_text(json.dumps(tj, indent=2), encoding="utf-8")
        (at / "data" / "pools" / "demo").mkdir(parents=True)
        (at / "data" / "pools" / "demo" / "evidence.sqlite3").write_bytes(b"x")
        (at / "data" / "jobs").mkdir(parents=True)
        (at / "data" / "jobs" / "harvest-demo.cmd").write_bytes(b"@echo off\r\npython -m harvest.demo --store x\r\n")
        (at / "DECISIONS.md").write_text("| D999 | **Demo feed on.** | Max | DECIDED |\n", encoding="utf-8")

        def runner(cmd):
            if cmd[0] == "git" and "log" in cmd:
                return 0, "abc1234\n"
            if cmd[0] == "git" and "ls-tree" in cmd:
                return 0, "160000 commit abc1234ffff\ttv-harvest\n"
            if cmd[0] == "git":
                return 0, ""
            return 0, "Status: Ready\nLast Run Time: 10/24/2026 7:20:02 AM\nLast Result: 0\nNext Run Time: x\n"

        rows = status("demo", r, ["FAKE_API_KEY"], runner, getter, at)
        v = {s: verdict for verdict, s, _ in rows}
        ok["a complete fake source: every step OK"] = all(x == "OK" for x in v.values()) and len(v) == 10
        text = "\n".join(format_rows("demo", rows))
        ok["the key value is never printed"] = key not in text

        (r / "tests" / "fixtures" / "demo_quotes_2026-10-24.json").write_text('{"url": "x?apikey=%s"}' % key, encoding="utf-8")
        rows = status("demo", r, ["FAKE_API_KEY"], runner, getter, at)
        kv = [x for x in rows if x[1] == "key not in fixtures"][0]
        ok["planted key VALUE in a fixture is caught (MISSING), name shown, value not"] = (
            kv[0] == "MISSING" and "FAKE_API_KEY" in kv[2] and key not in kv[2])
        hits, unchecked, _ = scan(r / "tests" / "fixtures", ["FAKE_API_KEY", "UNSET_KEY"], getter)
        ok["scan: names the leaking file; an unset name is reported unchecked"] = (
            hits == [("demo_quotes_2026-10-24.json", "FAKE_API_KEY")] and unchecked == ["UNSET_KEY"])

        tj["checks"][1] = {"id": "x[a]", "test": "tests/test_demo.py::test_refuses_html[a]", "status": "passing"}
        (r / "tests.json").write_text(json.dumps(tj, indent=2), encoding="utf-8")
        rows = status("demo", r, [], runner, getter, at)
        ok["a parametrized id fn[a] counts as registered"] = [x for x in rows if x[1] == "tests.json"][0][0] == "OK"
        tj["checks"].pop()
        (r / "tests.json").write_text(json.dumps(tj, indent=2), encoding="utf-8")
        rows = status("demo", r, [], runner, getter, at)
        t = [x for x in rows if x[1] == "tests.json"][0]
        ok["planted: an unregistered test function is MISSING in tests.json"] = t[0] == "MISSING" and "1/2" in t[2]
        ok["stanza: prints the missing tests.json entry and every recipe field"] = (
            tests_json_entries(r, "demo") == [{"id": "test_refuses_html", "test": "tests/test_demo.py::test_refuses_html",
                                               "status": "passing"}]
            and all(f"\n{f} = " in "\n" + stanza_text("demo") for f in FIELDS))

        (at / "DECISIONS.md").write_text("| D998 | other |\n", encoding="utf-8")
        (at / "data" / "jobs" / "harvest-demo.cmd").unlink()
        rows = status("demo", r, [], lambda c: (1, "") if c[0] == "schtasks" else runner(c), getter, at)
        v = {s: verdict for verdict, s, _ in rows}
        ok["no D row and no job file: both MISSING"] = v["D row"] == "MISSING" and v["scheduled task"] == "MISSING"
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)} checks passed")
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main())
