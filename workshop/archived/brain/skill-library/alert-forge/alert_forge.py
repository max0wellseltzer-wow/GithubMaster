"""alert_forge - may this alert rule set ship? (backs alert-forge)

Audits an alert rules TOML against the code that loads it, the tests that guard it and the forward record that
calibrates it:
  UNKNOWN_KEY      a key in any rule table is not in the loader's allowed set (read from a Python file's set literal,
                   e.g. RULE_KEYS, with ast - nothing is imported or run), with a did-you-mean
  NO_COOLDOWN      a rule (after [defaults] is merged in) has no positive cooldown key
  NO_BUDGET        a rule has no positive budget key
  NO_PLANTED_FIRE  no test function proves an alert FIRES on a planted event (name or body mentions plant / fires /
                   trigger / entry, and the body asserts)
  NO_QUIET_NOISE   no test proves the rules stay QUIET on noise (name or body mentions noise / random / shuffle / null /
                   synthetic, and the body asserts)
  per named rule table: own tests are listed (OWN 0 is reported, not a blocker)
With --record (JSONL of fired alerts with an outcome field) each group gets n, hit rate and a Wilson 95% interval;
n < --min-n (50) is UNDERPOWERED. Verdict SHIP when no blocker, else HOLD. Read-only.

    python alert_forge.py RULES.toml --keys-from LOADER.py[:RULE_KEYS] --tests TESTS_DIR_OR_FILE
                          [--cooldown-key cooldown_s] [--budget-key daily_budget] [--rules-table layout]
                          [--record ALERTS.jsonl --by layout --hit hit] [--min-n 50]
    python alert_forge.py --selftest
Exit 0 SHIP, 1 HOLD, 2 bad arguments.
"""
from __future__ import annotations

import ast
import difflib
import json
import math
import re
import sys
import tempfile
import tomllib
from pathlib import Path

FIRE = re.compile(r"plant|fires?\b|fires_|trigger|entry|enters?\b", re.I)
NOISE = re.compile(r"noise|random|shuffl|\bnull\b|_null|synthetic|white_?noise", re.I)


def keys_from(spec: str) -> set:
    head, _, tail = spec.rpartition(":")                  # rpartition: a Windows drive colon is not a name
    if head and tail.isidentifier():
        path, name = head, tail
    else:
        path, name = spec, "RULE_KEYS"
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == name for t in targets):
                val = ast.literal_eval(node.value)
                return set(val)
    raise ValueError(f"{name} not found as a literal in {path}")


def rule_tables(raw: dict, table: str) -> dict:
    """{'defaults': {...}, '<table>.<name>': {...merged with defaults}}"""
    d = raw.get("defaults", {})
    out = {"defaults": dict(d)}
    for name, t in (raw.get(table) or {}).items():
        if isinstance(t, dict):
            out[f"{table}.{name}"] = {**d, **t}
    return out


def test_functions(path: Path) -> list:
    files = [path] if path.is_file() else sorted(path.rglob("test_*.py"))
    out = []
    for f in files:
        src = f.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                body = ast.get_source_segment(src, node) or ""
                asserts = any(isinstance(n, ast.Assert) for n in ast.walk(node)) or "assert" in body or "raises" in body
                out.append({"file": f.name, "name": node.name, "body": body, "asserts": asserts})
    return out


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def audit(rules_path, allowed, tests_path, cooldown_key="cooldown_s", budget_key="daily_budget", table="layout",
          record=None, by="layout", hit="hit", min_n=50) -> dict:
    raw = tomllib.loads(Path(rules_path).read_text(encoding="utf-8"))
    rows, blockers = [], 0
    rules = rule_tables(raw, table)
    for tname, t in [("defaults", raw.get("defaults", {}))] + [
            (f"{table}.{n}", v) for n, v in (raw.get(table) or {}).items() if isinstance(v, dict)]:
        for k in t:
            if allowed is not None and k not in allowed:
                near = difflib.get_close_matches(k, sorted(allowed), n=1)
                rows.append(("UNKNOWN_KEY", tname, f"{k}" + (f" (did you mean {near[0]}?)" if near else "")))
    for rname, r in rules.items():
        if not (isinstance(r.get(cooldown_key), (int, float)) and r.get(cooldown_key) > 0):
            rows.append(("NO_COOLDOWN", rname, f"{cooldown_key} missing or not > 0"))
        if not (isinstance(r.get(budget_key), (int, float)) and r.get(budget_key) > 0):
            rows.append(("NO_BUDGET", rname, f"{budget_key} missing or not > 0"))
    tests = test_functions(Path(tests_path)) if tests_path else []
    fire = [t for t in tests if t["asserts"] and FIRE.search(t["name"] + " " + t["body"])]
    noise = [t for t in tests if t["asserts"] and NOISE.search(t["name"] + " " + t["body"])]
    if not fire:
        rows.append(("NO_PLANTED_FIRE", "tests", f"{len(tests)} test(s), none proves a planted event fires"))
    if not noise:
        rows.append(("NO_QUIET_NOISE", "tests", f"{len(tests)} test(s), none proves silence on noise"))
    blockers = len(rows)
    own = {}
    for rname in rules:
        if rname == "defaults":
            continue
        short = rname.split(".", 1)[1]
        own[rname] = sum(1 for t in tests if short in t["body"])
    calib = {}
    if record:
        with open(record, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if hit not in rec:
                    continue
                g = str(rec.get(by, "?"))
                n, k = calib.get(g, (0, 0))
                calib[g] = (n + 1, k + (1 if rec[hit] in (1, True, "1", "true", "hit", "HIT") else 0))
    cal_rows = []
    for g, (n, k) in sorted(calib.items()):
        lo, hi = wilson(k, n)
        cal_rows.append({"group": g, "n": n, "hits": k, "rate": k / n if n else 0.0, "lo": lo, "hi": hi,
                         "status": "UNDERPOWERED" if n < min_n else "CALIBRATED"})
    return {"rows": rows, "blockers": blockers, "verdict": "HOLD" if blockers else "SHIP", "fire_tests": len(fire),
            "noise_tests": len(noise), "tests": len(tests), "own": own, "calibration": cal_rows}


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    args, o = list(argv), {}
    names = ("--keys-from", "--keys", "--tests", "--cooldown-key", "--budget-key", "--rules-table", "--record", "--by",
             "--hit", "--min-n")
    try:
        for f in names:
            if f in args:
                i = args.index(f)
                o[f] = args[i + 1]
                del args[i:i + 2]
    except IndexError:
        print("REFUSED: a flag is missing its value", file=sys.stderr)
        return 2
    if len(args) != 1 or args[0].startswith("--") or not Path(args[0]).is_file():
        print(__doc__)
        return 2
    try:
        allowed = keys_from(o["--keys-from"]) if "--keys-from" in o else (
            set(o["--keys"].split(",")) if "--keys" in o else None)
        r = audit(args[0], allowed, o.get("--tests"), o.get("--cooldown-key", "cooldown_s"),
                  o.get("--budget-key", "daily_budget"), o.get("--rules-table", "layout"), o.get("--record"),
                  o.get("--by", "layout"), o.get("--hit", "hit"), int(o.get("--min-n", 50)))
    except (ValueError, OSError, tomllib.TOMLDecodeError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    for kind, where, detail in r["rows"]:
        print(f"{kind:<16} {where:<24} {detail}")
    print(f"tests: {r['tests']} total, {r['fire_tests']} planted-fire, {r['noise_tests']} quiet-on-noise")
    for name, n in r["own"].items():
        print(f"OWN {n:<3} {name}")
    for c in r["calibration"]:
        print(f"CAL {c['group']:<20} n={c['n']:<5} hit {c['rate']:.2f} [{c['lo']:.2f}, {c['hi']:.2f}] {c['status']}")
    if allowed is None:
        print("note: no --keys-from/--keys, unknown keys not checked")
    print(f"VERDICT {r['verdict']} ({r['blockers']} blocker(s))")
    return 0 if r["verdict"] == "SHIP" else 1


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "loader.py").write_text('RULE_KEYS = {"channels", "cooldown_s", "daily_budget", "priority"}\n',
                                      encoding="utf-8")
        good = td / "good.toml"
        good.write_text('[defaults]\nchannels = ["jsonl"]\ncooldown_s = 900\ndaily_budget = 50\n\n'
                        '[layout."gap"]\npriority = 2\n', encoding="utf-8")
        tests = td / "tests"
        tests.mkdir()
        (tests / "test_alerts.py").write_text(
            "def test_planted_entry_fires_once():\n    assert fire('gap') == 1\n\n"
            "def test_random_noise_world_stays_quiet():\n    assert run_noise() == 0\n", encoding="utf-8")
        allowed = keys_from(str(td / "loader.py"))
        r = audit(good, allowed, tests)
        ok["keys are read from the loader's set literal without importing it"] = allowed == {
            "channels", "cooldown_s", "daily_budget", "priority"}
        ok["a complete rule set with fire and noise tests SHIPs"] = r["verdict"] == "SHIP" and r["rows"] == []
        ok["a named rule's own tests are counted"] = r["own"] == {"layout.gap": 1}
        bad = td / "bad.toml"
        bad.write_text('[defaults]\nchannels = ["jsonl"]\ncooldwn_s = 900\ndaily_budget = 0\n\n'
                       '[layout."gap"]\ncooldown_s = 60\n\n[layout."z"]\ncooldown_s = 0\n', encoding="utf-8")
        rb = audit(bad, allowed, tests)
        kinds = [(k, w) for k, w, _ in rb["rows"]]
        ok["a misspelt key is UNKNOWN_KEY with a did-you-mean"] = any(
            k == "UNKNOWN_KEY" and "cooldown_s" in d for k, _, d in rb["rows"])
        ok["a rule without a positive cooldown is NO_COOLDOWN (defaults only, the table sets its own)"] = (
            ("NO_COOLDOWN", "defaults") in kinds and ("NO_COOLDOWN", "layout.gap") not in kinds and ("NO_COOLDOWN", "layout.z") in kinds)
        ok["a zero budget is NO_BUDGET and inherited by the table"] = (
            ("NO_BUDGET", "defaults") in kinds and ("NO_BUDGET", "layout.gap") in kinds)
        (tests / "test_alerts.py").write_text(
            "def test_planted_entry_fires_once():\n    assert fire('gap') == 1\n\n"
            "def test_noise_world_run():\n    run_noise()\n", encoding="utf-8")
        rn = audit(good, allowed, tests)
        ok["a noise test that asserts nothing does not count (NO_QUIET_NOISE)"] = (
            rn["verdict"] == "HOLD" and any(k == "NO_QUIET_NOISE" for k, _, _ in rn["rows"]))
        (tests / "test_alerts.py").write_text("def test_cooldown_holds():\n    assert 1\n", encoding="utf-8")
        rf = audit(good, allowed, tests)
        ok["no planted-fire test is NO_PLANTED_FIRE"] = any(k == "NO_PLANTED_FIRE" for k, _, _ in rf["rows"])
        rec = td / "alerts.jsonl"
        rec.write_text("\n".join([json.dumps({"layout": "gap", "hit": i % 2}) for i in range(60)] +
                                 [json.dumps({"layout": "orb", "hit": True})] * 10 + ["garbage"]) + "\n",
                       encoding="utf-8")
        rc = audit(good, allowed, tests, record=rec)
        cal = {c["group"]: c for c in rc["calibration"]}
        ok["calibration: n and hit rate per group, Wilson interval brackets the rate"] = (
            cal["gap"]["n"] == 60 and cal["gap"]["hits"] == 30 and cal["gap"]["lo"] < 0.5 < cal["gap"]["hi"])
        ok["n below 50 is UNDERPOWERED, 50+ is CALIBRATED"] = (
            cal["orb"]["status"] == "UNDERPOWERED" and cal["orb"]["hits"] == 10 and cal["gap"]["status"] == "CALIBRATED")
        import contextlib, io
        (tests / "test_alerts.py").write_text(
            "def test_planted_entry_fires_once():\n    assert fire('gap') == 1\n\n"
            "def test_random_noise_world_stays_quiet():\n    assert run_noise() == 0\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc0 = main([str(good), "--keys-from", str(td / "loader.py"), "--tests", str(tests)])
            rc1 = main([str(bad), "--keys-from", str(td / "loader.py"), "--tests", str(tests)])
            rc2 = main([str(good), "--keys-from", str(td / "loader.py") + ":NOPE"])
        ok["exit 0 SHIP, 1 HOLD, 2 when the key set is not found"] = (rc0, rc1, rc2) == (0, 1, 2)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
