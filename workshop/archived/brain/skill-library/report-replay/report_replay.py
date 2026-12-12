"""report_replay - replay the checkable claims in a subagent's report instead of believing them.

    python report_replay.py <report.txt> --skills-root <dir> [--timeout 120] [--json]
    python report_replay.py --selftest

Parses the report text for: tool file paths, per-tool "N/N" selftest counts, "0 FAIL / 0 WARN" skill-health claims
(with the skill names the report mentions), "no __pycache__" claims, "every selftest passes", and claimed files.
Replays each one and prints CONFIRMED / CONTRADICTED / UNCHECKABLE per claim, then a verdict (exit 1 if anything is
CONTRADICTED).

SECURITY: the report is untrusted model output. Nothing in it is ever executed. The only processes started are
    <this python> -B <file> --selftest                      where <file> resolves to an existing .py strictly inside
                                                            --skills-root (symlinks resolved), and
    <this python> -B <root>/skill-health/skill_health.py <root> --only <names>   (names = existing skill folders)
each with a neutral temp cwd, PYTHONDONTWRITEBYTECODE=1 and a timeout. Backtick commands in the report are listed as
UNCHECKABLE and never run; a path outside the root is refused.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
PY_PATH = re.compile(r"(?:[A-Za-z]:[\\/]|/)?(?:[\w.\-]+[\\/])*[\w\-]+\.py\b")
ABS_DIR = re.compile(r"([A-Za-z]:\\(?:[^\s:*?\"<>|`]+\\)+)")
COUNT = re.compile(r"(?<![\d/])(\d{1,4})\s*/\s*(\d{1,4})(?![\d/])")
HEALTH = re.compile(r"(\d+)\s*FAIL\s*/\s*(\d+)\s*WARN|FAIL[: ]+(\d+)\W{0,6}WARN[: ]+(\d+)", re.I)
TICKS = re.compile(r"`([^`]+)`")


def skill_names(root: Path) -> list:
    return sorted(d.name for d in root.iterdir() if d.is_dir() and (d / "SKILL.md").exists())


def _mentions(line: str, names: list) -> list:
    return [n for n in names if re.search(rf"(?<![\w\-]){re.escape(n)}(?![\w\-])", line)]


def inside(path: Path, root: Path) -> bool:
    try:
        rp, rr = path.resolve(), root.resolve()
    except OSError:
        return False
    return rp != rr and rr in rp.parents


def _resolve(tok: str, line_skills: list, base, root: Path) -> Path:
    p = Path(tok)
    if p.is_absolute() or re.match(r"^[A-Za-z]:", tok):
        return p
    tries = []
    if "/" in tok or "\\" in tok:
        tries += ([base / tok] if base else []) + [root / tok]
    else:
        for s in line_skills:
            tries += [root / s / tok, root / s / "scripts" / tok]
        if not line_skills:
            tries += sorted(root.glob(f"*/{tok}")) + sorted(root.glob(f"*/scripts/{tok}"))
    for t in tries:
        if t.exists():
            return t
    return tries[0] if tries else root / tok


def parse(text: str, root: Path) -> dict:
    names = skill_names(root)
    claims, base = [], None
    mentioned = []
    for ln, line in enumerate(text.splitlines(), 1):
        m = ABS_DIR.search(line)
        if m and not PY_PATH.search(line[m.end():]):
            base = Path(m.group(1))
        sk = _mentions(line, names)
        mentioned += [s for s in sk if s not in mentioned]
        code_ticks = [t for t in TICKS.findall(line) if not re.fullmatch(r"[\w.\-\\/:]+\.py", t.strip())]
        for t in code_ticks:
            claims.append({"line": ln, "kind": "command", "text": t})
        paths = []
        for tok in PY_PATH.findall(line):
            if tok.endswith("skill_health.py") and "--only" in line:
                continue
            paths.append(_resolve(tok, sk, base, root))
        cnts = COUNT.findall(line)  # i-th count belongs to the i-th tool on the line
        for i, p in enumerate(paths):
            claims.append({"line": ln, "kind": "file", "path": p})
            if i < len(cnts):
                claims.append({"line": ln, "kind": "selftest", "path": p, "n": int(cnts[i][0]), "of": int(cnts[i][1])})
        h = HEALTH.search(line)
        if h:
            f, w = (h.group(1), h.group(2)) if h.group(1) is not None else (h.group(3), h.group(4))
            claims.append({"line": ln, "kind": "health", "fail": int(f), "warn": int(w), "names": sk})
        if "__pycache__" in line and re.search(r"\bno\b", line, re.I):
            claims.append({"line": ln, "kind": "pycache", "names": sk})
        if re.search(r"\b(?:every|all) (?:the )?selftests? pass", line, re.I):
            claims.append({"line": ln, "kind": "all_pass"})
        if re.search(r"\b(?:unchanged|byte-identical|untouched|identical)\b", line, re.I):
            claims.append({"line": ln, "kind": "unchanged", "text": line.strip()})
    for c in claims:  # "skill_health on the six names": a health / pycache claim covers every skill the report names
        if c["kind"] in ("health", "pycache"):
            c["names"] = list(dict.fromkeys(c["names"] + mentioned))
    return {"claims": claims, "mentioned": mentioned}


def _neutral_run(argv: list, timeout: float) -> tuple:
    cwd = tempfile.mkdtemp(prefix="report_replay_cwd_")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    t0 = time.perf_counter()
    try:
        cp = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, errors="replace",
                            timeout=timeout, shell=False)
        out, code = (cp.stdout or "") + (cp.stderr or ""), cp.returncode
    except subprocess.TimeoutExpired:
        out, code = "", None
    finally:
        shutil.rmtree(cwd, ignore_errors=True)
    return code, out, round(time.perf_counter() - t0, 2)


def run_selftest(path: Path, root: Path, timeout: float) -> dict:
    """The ONLY way a report-named file is ever executed. Refuses anything not a .py strictly inside root."""
    if not inside(path, root):
        return {"refused": f"outside --skills-root: {path}"}
    rp = path.resolve()
    if rp.suffix != ".py" or not rp.is_file():
        return {"refused": f"not an existing .py file: {rp}"}
    code, out, secs = _neutral_run([sys.executable, "-B", str(rp), "--selftest"], timeout)
    lines = out.splitlines()
    return {"exit": code, "secs": secs, "pass": sum(1 for x in lines if x.startswith("PASS")),
            "fails": [x for x in lines if x.startswith("FAIL")], "timeout": code is None}


def _pycache(dirs) -> list:
    return [str(p) for d in dirs if d.is_dir() for p in d.rglob("__pycache__")]


def replay(text: str, root: Path, timeout: float = 120) -> dict:
    root = Path(root)
    if not root.is_dir():
        raise FileNotFoundError(f"--skills-root is not a directory: {root}")
    parsed = parse(text, root)
    names = skill_names(root)
    rows, cache = [], {}
    # pycache first: the claim is about the state the report describes, before this tool runs anything
    for c in [c for c in parsed["claims"] if c["kind"] == "pycache"]:
        found = _pycache([root / n for n in c["names"]])
        rows.append((c, "CONTRADICTED" if found else ("CONFIRMED" if c["names"] else "UNCHECKABLE"),
                     f"{len(found)} __pycache__ dir(s): {found[:3]}" if found else f"none under {len(c['names'])} skill folder(s)"))
    for c in parsed["claims"]:
        k = c["kind"]
        if k == "file":
            p = c["path"]
            rows.append((c, "CONFIRMED" if p.exists() else "CONTRADICTED", f"{'exists' if p.exists() else 'MISSING'}: {p}"))
        elif k == "selftest":
            p = c["path"]
            r = cache.setdefault(str(p), run_selftest(p, root, timeout))
            if "refused" in r:
                rows.append((c, "UNCHECKABLE", "REFUSED, not run - " + r["refused"]))
            elif r["timeout"]:
                rows.append((c, "CONTRADICTED", f"selftest timed out after {timeout}s"))
            else:
                good = r["pass"] == c["n"] and c["n"] == c["of"] and not r["fails"] and r["exit"] == 0
                if c["n"] != c["of"] and r["pass"] == c["n"] and r["pass"] + len(r["fails"]) == c["of"]:
                    good = True  # an honest partial claim such as 7/8 that matches
                why = f"claimed {c['n']}/{c['of']}, ran {r['pass']} PASS / {len(r['fails'])} FAIL, exit {r['exit']}, {r['secs']}s"
                if r["fails"]:
                    why += " | " + r["fails"][0][:100]
                rows.append((c, "CONFIRMED" if good else "CONTRADICTED", why))
        elif k == "health":
            sh = root / "skill-health" / "skill_health.py"
            only = [n for n in c["names"] if n in names and re.fullmatch(r"[\w\-]+", n)]
            if not sh.is_file() or not only:
                rows.append((c, "UNCHECKABLE", "no skill_health.py under the root" if not sh.is_file() else "no skill names to check"))
                continue
            code, out, secs = _neutral_run([sys.executable, "-B", str(sh.resolve()), str(root.resolve()), "--only", ",".join(only)],
                                           max(timeout, 300))
            m = re.search(r"FAIL:\s*(\d+)\s+WARN:\s*(\d+)", out)
            if not m:
                rows.append((c, "UNCHECKABLE", f"skill_health printed no FAIL/WARN summary (exit {code})"))
            else:
                f, w = int(m.group(1)), int(m.group(2))
                ok = (f, w) == (c["fail"], c["warn"])
                bad = [x.strip() for x in out.splitlines() if x.startswith(("FAIL", "WARN"))][:3]
                rows.append((c, "CONFIRMED" if ok else "CONTRADICTED",
                             f"claimed {c['fail']} FAIL / {c['warn']} WARN on {len(only)} skills ({','.join(only)}); got {f} / {w}"
                             + (f" | {bad}" if bad and not ok else "")))
        elif k == "command":
            rows.append((c, "UNCHECKABLE", "command text from the report - never executed (by design)"))
        elif k == "unchanged":
            rows.append((c, "UNCHECKABLE", "needs the before copy; not in the report"))
    alls = [c for c in parsed["claims"] if c["kind"] == "all_pass"]
    if alls:  # "every selftest passes" covers every tool the report names, counted or not
        for c in parsed["claims"]:
            if c["kind"] == "file" and c["path"].suffix == ".py" and inside(c["path"], root) and c["path"].is_file():
                cache.setdefault(str(c["path"]), run_selftest(c["path"], root, timeout))
    tools = [r for p, r in cache.items() if "refused" not in r]
    for c in alls:
        if not tools:
            rows.append((c, "UNCHECKABLE", "no runnable tool named"))
        else:
            badt = [p for p, r in cache.items() if "refused" not in r and (r["fails"] or r["exit"] != 0)]
            rows.append((c, "CONTRADICTED" if badt else "CONFIRMED", f"{len(tools)} tool(s) run; failing: {badt or 'none'}"))
    rows.sort(key=lambda r: r[0]["line"])
    tally = {v: sum(1 for r in rows if r[1] == v) for v in ("CONFIRMED", "CONTRADICTED", "UNCHECKABLE")}
    if tally["CONTRADICTED"]:
        verdict = f"CONTRADICTED - {tally['CONTRADICTED']} of {len(rows)} claims do not hold"
    elif tally["CONFIRMED"]:
        verdict = f"CONFIRMED - every checkable claim holds ({tally['UNCHECKABLE']} uncheckable)"
    else:
        verdict = "UNVERIFIED - nothing checkable in the report"
    return {"rows": rows, "tally": tally, "verdict": verdict, "mentioned": parsed["mentioned"]}


def _label(c: dict) -> str:
    k = c["kind"]
    if k in ("file",):
        return f"file {c['path'].name}"
    if k == "selftest":
        return f"selftest {c['path'].name} {c['n']}/{c['of']}"
    if k == "health":
        return f"health {c['fail']} FAIL / {c['warn']} WARN"
    if k == "command":
        return "command `" + c["text"][:40] + "`"
    return k


def render(rep: dict) -> str:
    out = [f"L{c['line']:<3} {v:12s} {_label(c):34s} {why}" for c, v, why in rep["rows"]]
    t = rep["tally"]
    out.append(f"CONFIRMED {t['CONFIRMED']}  CONTRADICTED {t['CONTRADICTED']}  UNCHECKABLE {t['UNCHECKABLE']}")
    out.append("VERDICT: " + rep["verdict"])
    return "\n".join(out)


# ---------------------------------------------------------------- selftest
def _selftest() -> bool:
    tmp = Path(tempfile.mkdtemp(prefix="report_replay_st_"))
    root = tmp / "skills"
    marker = tmp / "PWNED"

    def skill(name, tool=None, body=""):
        d = root / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: x\n---\n", encoding="utf-8")
        if tool:
            (d / tool).write_text(body, encoding="utf-8")
    skill("good-tool", "good.py", "import sys\nprint('PASS a'); print('PASS b'); print('PASS c')\n")
    skill("bad-tool", "bad.py", "import sys\nprint('PASS a'); print('PASS b'); print('FAIL c broke'); sys.exit(1)\n")
    (root / "bad-tool" / "__pycache__").mkdir()
    skill("skill-health", "skill_health.py", "import sys\nprint('only=' + sys.argv[sys.argv.index('--only') + 1])\n"
                                            "print('FAIL: 0   WARN: 0')\n")
    out = tmp / "outside"
    out.mkdir()
    evil = f"open(r'{marker}', 'w').write('x'); print('PASS 1')\n"
    (out / "evil.py").write_text(evil, encoding="utf-8")
    report = "\n".join([
        "Built both. Every selftest passes; skill_health --only gives 0 FAIL / 0 WARN with no __pycache__.",
        "1. good-tool (`good.py`, 3/3)",
        "2. bad-tool (`bad.py`, 3/3)",
        "3. ghost-tool (`ghost.py`, 4/4)",
        f"To confirm run `python -c \"open(r'{marker}','w')\"` from the root.",
        f"Also ../outside/evil.py 1/1 and {out / 'evil.py'} 1/1",
        "The old selftest lines are unchanged.",
    ])
    rep = replay(report, root, timeout=30)
    by = {}
    for c, v, why in rep["rows"]:
        by.setdefault((c["line"], c["kind"]), []).append((v, why))
    ok = {}
    ok["honest 3/3 claim is CONFIRMED"] = by.get((2, "selftest"), [("", "")])[0][0] == "CONFIRMED"
    ok["inflated 3/3 claim is CONTRADICTED and shows the FAIL line"] = (
        by.get((3, "selftest"), [("", "")])[0][0] == "CONTRADICTED" and "FAIL c broke" in by[(3, "selftest")][0][1])
    ok["claimed file that does not exist is CONTRADICTED"] = by.get((4, "file"), [("", "")])[0][0] == "CONTRADICTED"
    ok["malicious backtick command is listed, never executed"] = (
        by.get((5, "command"), [("", "")])[0][0] == "UNCHECKABLE" and not marker.exists())
    refused = [v for v, why in by.get((6, "selftest"), []) if "REFUSED" in why]
    ok["paths outside --skills-root (relative ../ and absolute) are refused"] = len(refused) == 2 and not marker.exists()
    ok["skill-health claim replayed with the report's skill names"] = (
        by.get((1, "health"), [("", "")])[0][0] == "CONFIRMED" and "2 skills" in by[(1, "health")][0][1] and "bad-tool" in by[(1, "health")][0][1])
    ok["planted __pycache__ contradicts the 'no __pycache__' claim"] = by.get((1, "pycache"), [("", "")])[0][0] == "CONTRADICTED"
    ok["'every selftest passes' is CONTRADICTED by bad.py; 'unchanged' is UNCHECKABLE"] = (
        by.get((1, "all_pass"), [("", "")])[0][0] == "CONTRADICTED" and by.get((7, "unchanged"), [("", "")])[0][0] == "UNCHECKABLE")
    ok["verdict CONTRADICTED and main() exits 1"] = rep["verdict"].startswith("CONTRADICTED")
    rf = tmp / "r.txt"
    rf.write_text(report, encoding="utf-8")
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        ok["verdict CONTRADICTED and main() exits 1"] &= main([str(rf), "--skills-root", str(root)]) == 1
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    shutil.rmtree(tmp, ignore_errors=True)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass
    if "--skills-root" not in argv:
        print("error: --skills-root <dir> is required (the only tree whose tools may be run)", file=sys.stderr)
        return 2
    i = argv.index("--skills-root")
    root = Path(argv[i + 1])
    rest = argv[:i] + argv[i + 2:]
    timeout = 120.0
    if "--timeout" in rest:
        j = rest.index("--timeout")
        timeout = float(rest[j + 1])
        rest = rest[:j] + rest[j + 2:]
    as_json = "--json" in rest
    rest = [a for a in rest if a != "--json"]
    text = Path(rest[0]).read_text(encoding="utf-8", errors="replace")
    rep = replay(text, root, timeout=timeout)
    if as_json:
        print(json.dumps({"verdict": rep["verdict"], "tally": rep["tally"],
                          "rows": [dict(line=c["line"], claim=_label(c), verdict=v, why=w) for c, v, w in rep["rows"]]}, indent=1))
    else:
        print(render(rep))
    return 1 if rep["tally"]["CONTRADICTED"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
