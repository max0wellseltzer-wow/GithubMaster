"""wired - for every built component say BUILT / INSTALLED / SCHEDULED / RAN with the proof, so "it's done" can never
mean "the file exists" (backs the built-not-wired skill, candidate #65).

Components come from a JSON list (--components) and/or discovery (--hooks-dir: every *.py there is a hook):
  {"name": "guard", "kind": "hook|job|cli|skill", "path": "<file or folder>", "task": "<scheduled task name>",
   "log": "<glob of log/output files>", "match": "<text a log line must contain>"}
Evidence used:
  BUILT      the path exists
  INSTALLED  hook: a --settings file (settings.json) names the script's file name in a hook command;
             skill: the folder exists under a --skills-root
  SCHEDULED  job: a row of `schtasks /query /fo csv /v` output (--schtasks FILE, or --schtasks-live) has the task
             name, and its Task To Run names the script (else SCHEDULED? with the command shown)
  RAN        a --log file modified in the last --days days (containing --match when given), or the task's Last Run
             Time within --days with Last Result 0
Verdict: WIRED (every step its kind needs), WIRED-RUN-UNPROVEN (wired, no log/task given to prove a run), BUILT-NOT-WIRED (built, a needed step missing - named),
NOT-RUN (wired but no run in the window), MISSING (not built). cli components need only BUILT and RAN.

    python wired.py [--components C.json] [--hooks-dir DIR] [--settings S.json ...] [--skills-root DIR ...]
                    [--schtasks FILE | --schtasks-live] [--days 7] [--json]
    python wired.py --selftest
Exit 0 all WIRED or WIRED-RUN-UNPROVEN, 1 anything else, 2 bad args. Reads only (schtasks /query is read-only). Stdlib only.
"""
from __future__ import annotations

import csv
import datetime as dt
import glob
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

NEEDS = {"hook": ["BUILT", "INSTALLED"], "job": ["BUILT", "SCHEDULED"], "skill": ["BUILT", "INSTALLED"], "cli": ["BUILT"]}


def _hook_commands(settings_files: list) -> list:
    cmds = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("type") == "command" and "command" in o:
                cmds.append(str(o["command"]))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for s in settings_files:
        try:
            walk(json.loads(Path(s).read_text(encoding="utf-8")).get("hooks", {}))
        except (OSError, ValueError, AttributeError):
            continue
    return cmds


def parse_schtasks(text: str) -> list:
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        if r.get("TaskName") and r.get("TaskName") != "TaskName":
            rows.append({k.strip(): (v or "").strip() for k, v in r.items() if k})
    return rows


def _parse_time(s: str):
    for fmt in ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %H:%M:%S", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def check(comp: dict, hooks: list, skills_roots: list, tasks: list, days: float, now: float) -> dict:
    kind = comp.get("kind", "cli")
    p = Path(comp.get("path", ""))
    fname = p.name.lower()
    steps, proof = {}, {}
    steps["BUILT"] = bool(comp.get("path")) and p.exists()
    proof["BUILT"] = str(p) if steps["BUILT"] else f"not found: {p}"
    if kind == "hook":
        hit = [c for c in hooks if fname and fname in c.replace("\\", "/").lower()]
        steps["INSTALLED"] = bool(hit)
        proof["INSTALLED"] = hit[0] if hit else "no hook command in the settings files names " + p.name
    if kind == "skill":
        hit = [str(Path(r) / p.name) for r in skills_roots if (Path(r) / p.name / "SKILL.md").exists()]
        steps["INSTALLED"] = bool(hit)
        proof["INSTALLED"] = hit[0] if hit else "not under any --skills-root"
    task_row = None
    if kind == "job":
        want = str(comp.get("task", "")).strip("\\").lower()
        task_row = next((r for r in tasks if r["TaskName"].strip("\\").lower().split("\\")[-1] == want), None)
        run = (task_row or {}).get("Task To Run", "")
        steps["SCHEDULED"] = bool(task_row) and (not fname or fname in run.replace("\\", "/").lower())
        proof["SCHEDULED"] = (f"task {task_row['TaskName']} runs: {run}" if task_row else
                              f"no scheduled task named {comp.get('task', '?')!r}")
        if task_row and not steps["SCHEDULED"]:
            proof["SCHEDULED"] = f"SCHEDULED? task exists but its command does not name {p.name}: {run}"
    ran, why = False, "no log or run time given"
    if comp.get("log"):
        files = sorted(glob.glob(comp["log"]), key=lambda f: -os.path.getmtime(f))
        fresh = [f for f in files if now - os.path.getmtime(f) <= days * 86400]
        if comp.get("match"):
            fresh = [f for f in fresh if comp["match"] in Path(f).read_text(encoding="utf-8", errors="replace")]
        ran = bool(fresh)
        why = (f"{fresh[0]} modified {time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(fresh[0])))}"
               if fresh else f"no file matching {comp['log']} {'containing ' + repr(comp['match']) + ' ' if comp.get('match') else ''}"
                             f"in the last {days:g} days")
    if not ran and task_row:
        last = _parse_time(task_row.get("Last Run Time", ""))
        res = task_row.get("Last Result", "")
        if last and (now - last.timestamp()) <= days * 86400 and res in ("0", "0x0"):
            ran, why = True, f"task last ran {task_row['Last Run Time']} result {res}"
        elif last:
            why = f"task last ran {task_row['Last Run Time']} result {res}"
    steps["RAN"], proof["RAN"] = ran, why
    need = NEEDS.get(kind, ["BUILT"])
    if not steps["BUILT"]:
        verdict = "MISSING"
    elif not all(steps.get(s) for s in need):
        verdict = "BUILT-NOT-WIRED (" + ", ".join(s for s in need if not steps.get(s)) + " missing)"
    elif not ran and why == "no log or run time given":
        verdict = "WIRED-RUN-UNPROVEN"
    elif not ran:
        verdict = "NOT-RUN"
    else:
        verdict = "WIRED"
    return {"name": comp.get("name", p.name), "kind": kind, "steps": steps, "proof": proof, "verdict": verdict}


def audit(components: list, settings: list, skills_roots: list, tasks: list, days: float = 7, now=None) -> list:
    now = time.time() if now is None else now
    hooks = _hook_commands(settings)
    return [check(c, hooks, skills_roots, tasks, days, now) for c in components]


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        hd = t / "hooks"
        hd.mkdir()
        (hd / "pre.py").write_text("# guard\n", encoding="utf-8")
        (hd / "post_guard.py").write_text("# built 10-10, never installed\n", encoding="utf-8")
        st = t / "settings.json"
        st.write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "python D:/proj/guard/hooks/pre.py"}]}]}}), encoding="utf-8")
        job = t / "nightly.ps1"
        job.write_text("x", encoding="utf-8")
        logs = t / "logs"
        logs.mkdir()
        (logs / "nightly_1016.log").write_text("NIGHTLY DONE\n", encoding="utf-8")
        old = logs / "cards_0901.log"
        old.write_text("CARD LOCKED\n", encoding="utf-8")
        sch = ('"HostName","TaskName","Next Run Time","Status","Last Run Time","Last Result","Task To Run"\n'
               '"PC","\\AutotradeNightly","10/17/2026 2:00:00 AM","Ready","10/16/2026 2:00:00 AM","0",'
               '"powershell -File D:\\proj\\nightly.ps1"\n'
               '"PC","\\AutotradeHourly","N/A","Ready","10/16/2026 5:00:00 AM","0","python other.py"\n'
               '"PC","\\AutotradeOld","N/A","Ready","10/01/2026 2:00:00 AM","0","powershell nightly.ps1"\n')
        tasks = parse_schtasks(sch)
        now = dt.datetime(2026, 10, 16, 12, 0).timestamp()
        comps = [{"name": "guard-pre", "kind": "hook", "path": str(hd / "pre.py"), "log": str(logs / "nightly_*.log")},
                 {"name": "guard-post", "kind": "hook", "path": str(hd / "post_guard.py")},
                 {"name": "nightly", "kind": "job", "path": str(job), "task": "AutotradeNightly"},
                 {"name": "hourly", "kind": "job", "path": str(job), "task": "AutotradeHourly"},
                 {"name": "cards", "kind": "cli", "path": str(job), "log": str(logs / "cards_*.log"), "match": "LOCKED"},
                 {"name": "ghost", "kind": "cli", "path": str(t / "nope.py")}]
        os.utime(logs / "nightly_1016.log", (now - 3600,) * 2)
        os.utime(old, (now - 40 * 86400,) * 2)          # 40 days before the audit's clock, not the wall clock
        r = {x["name"]: x for x in audit(comps, [str(st)], [], tasks, 7, now)}
        ok["installed hook with a fresh log -> WIRED, proof is the settings command"] = r["guard-pre"]["verdict"] == "WIRED" \
            and "pre.py" in r["guard-pre"]["proof"]["INSTALLED"]
        ok["hook built but not in settings -> BUILT-NOT-WIRED (INSTALLED missing)"] = \
            r["guard-post"]["verdict"] == "BUILT-NOT-WIRED (INSTALLED missing)"
        ok["scheduled job that ran today (result 0) -> WIRED via the task's last run"] = r["nightly"]["verdict"] == "WIRED" \
            and "last ran" in r["nightly"]["proof"]["RAN"]
        ok["task exists but runs another script -> SCHEDULED? and not wired"] = \
            r["hourly"]["verdict"].startswith("BUILT-NOT-WIRED") and "SCHEDULED?" in r["hourly"]["proof"]["SCHEDULED"]
        ok["cli whose only log is 40 days old -> NOT-RUN"] = r["cards"]["verdict"] == "NOT-RUN"
        ok["installed hook with no log given -> WIRED-RUN-UNPROVEN, not NOT-RUN"] = audit([comps[0] | {"log": ""}], [str(st)], [], [], 7, now)[0]["verdict"] == "WIRED-RUN-UNPROVEN"
        ok["job whose task last ran 15 days ago (result 0) -> NOT-RUN"] = audit(
            [{"name": "o", "kind": "job", "path": str(job), "task": "AutotradeOld"}], [], [], tasks, 7, now)[0]["verdict"] == "NOT-RUN"
        ok["missing file -> MISSING"] =r["ghost"]["verdict"] == "MISSING"
        sk = t / "skills"
        (sk / "paste-receipt").mkdir(parents=True)
        (sk / "paste-receipt" / "SKILL.md").write_text("x", encoding="utf-8")
        src = t / "build" / "paste-receipt"
        src.mkdir(parents=True)
        s1 = audit([{"name": "s", "kind": "skill", "path": str(src)}], [], [str(sk)], [], 7, now)[0]
        s2 = audit([{"name": "s", "kind": "skill", "path": str(src)}], [], [], [], 7, now)[0]
        ok["skill: installed only when it is under a skills root"] = s1["steps"]["INSTALLED"] and not s2["steps"]["INSTALLED"]
        cj = t / "c.json"
        cj.write_text(json.dumps(comps[:1]), encoding="utf-8")
        ok["main: discovery finds both hooks, unwired -> exit 1; bad arg -> 2"] = \
            main(["--hooks-dir", str(hd), "--settings", str(st)]) == 1 and main(["--bogus"]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    comps, settings, roots, tasks, days, as_json = [], [], [], [], 7.0, False
    it = iter(argv)
    for x in it:
        if x == "--components":
            comps += json.loads(Path(next(it, "")).read_text(encoding="utf-8"))
        elif x == "--hooks-dir":
            d = Path(next(it, ""))
            comps += [{"name": p.stem, "kind": "hook", "path": str(p)} for p in sorted(d.glob("*.py"))
                      if not p.name.startswith(("test_", "_"))]
        elif x == "--settings":
            settings.append(next(it, ""))
        elif x == "--skills-root":
            roots.append(next(it, ""))
        elif x == "--schtasks":
            tasks = parse_schtasks(Path(next(it, "")).read_text(encoding="utf-8", errors="replace"))
        elif x == "--schtasks-live":
            r = subprocess.run(["schtasks", "/query", "/fo", "csv", "/v"], capture_output=True)
            tasks = parse_schtasks(r.stdout.decode("utf-8", "replace"))
        elif x == "--days":
            days = float(next(it, "7"))
        elif x == "--json":
            as_json = True
        else:
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
    rows = audit(comps, settings, roots, tasks, days)
    if as_json:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print(f"{r['verdict']:<40} {r['kind']:<5} {r['name']}")
            for s, v in r["steps"].items():
                print(f"    {'yes' if v else 'NO ':<3} {s:<9} {r['proof'][s]}")
        n = sum(r["verdict"].startswith("WIRED") for r in rows)
        print(f"{n} of {len(rows)} WIRED")
    return 0 if rows and all(r["verdict"].startswith("WIRED") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
