"""run_forensics - "did the scheduled task run, and if not, why?" in one READ-ONLY command (Windows Task Scheduler).

Gathers, for one task and a time window:
  * state, last run, last result (decoded), next run       - schtasks /query /tn T /v /fo csv
  * time limit, WakeToRun, StartWhenAvailable, logon type,
    battery rules, multiple-instance policy                - schtasks /query /tn T /xml
  * TaskScheduler/Operational events in the window          - wevtutil qe (or the note that the log is disabled)
  * System sleep / wake / shutdown / crash events           - wevtutil qe System
  * a lock file (exists, age) and the tail of a run log     - --lock, --log
  * which session transcript created, changed, ran, ended or deleted the task  - --transcripts DIR
and prints a verdict: RAN-OK, RAN-FAILED, RUNNING, NOT-RUN-IN-WINDOW, DISABLED or NOT-REGISTERED, with the reasons.

    python run_forensics.py TASK [--hours 24 | --since ISO [--until ISO]] [--log PATH] [--lock PATH]
                            [--transcripts DIR] [--needs-hours H] [--dump-facts F.json]
    python run_forensics.py --facts F.json [--since ISO] ...      # diagnose saved facts offline
    python run_forensics.py --selftest

READ-ONLY by construction: every external command goes through _ro(), which only lets `schtasks /query ...`
and `wevtutil qe|gl ...` through and raises on anything else (no /create, /change, /run, /end, /delete, no
`wevtutil sl`). It never registers, starts, stops, enables or edits a task or a log.
Exit: 0 RAN-OK or RUNNING, 1 any other verdict, 2 bad args.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

RESULTS = {0x0: "SUCCESS", 0x1: "EXIT-1 (incorrect function / script error)", 0x2: "EXIT-2 (file not found)",
           0x41300: "READY", 0x41301: "RUNNING", 0x41302: "DISABLED", 0x41303: "NOT-YET-RUN",
           0x41306: "TERMINATED-BY-USER-OR-TIMEOUT", 0x41325: "QUEUED", 0x8004131F: "ALREADY-RUNNING",
           0xC000013A: "CTRL-C-OR-CONSOLE-CLOSED", 0x800710E0: "OPERATOR-REFUSED", 0x80070002: "FILE-NOT-FOUND",
           0xC0000142: "DLL-INIT-FAILED (often: no interactive desktop)"}
SCHED_EVENTS = {100: "STARTED", 101: "LAUNCH-FAILED", 102: "FINISHED", 103: "ACTION-FAILED", 106: "REGISTERED",
                110: "RUN-BY-USER", 111: "TERMINATED", 129: "PROCESS-CREATED", 140: "UPDATED", 141: "DELETED",
                142: "DISABLED", 200: "ACTION-STARTED", 201: "ACTION-COMPLETED", 322: "SKIPPED-ALREADY-RUNNING",
                329: "TIMED-OUT", 330: "STOPPED-BY-USER", 332: "SKIPPED-USER-NOT-LOGGED-ON"}
POWER = {("Microsoft-Windows-Kernel-Power", 42): "SLEEP", ("Microsoft-Windows-Kernel-Power", 107): "RESUME",
         ("Microsoft-Windows-Power-Troubleshooter", 1): "WAKE", ("Microsoft-Windows-Kernel-Power", 41): "CRASH-REBOOT",
         ("User32", 1074): "SHUTDOWN-REQUESTED", ("EventLog", 6006): "SHUTDOWN", ("EventLog", 6008): "UNEXPECTED-SHUTDOWN",
         ("EventLog", 6005): "BOOT", ("Microsoft-Windows-Kernel-General", 12): "BOOT",
         ("Microsoft-Windows-Kernel-General", 13): "SHUTDOWN"}
TASK_VERBS = re.compile(r"(schtasks(?:\.exe)?\b[^\n]*?/(create|change|run|end|delete)\b|"
                        r"\b(Register|Unregister|Start|Stop|Disable|Enable|Set)-ScheduledTask\b)", re.I)
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|\b[PA]K[A-Z0-9]{16,}\b"
                    r"|[\w.+-]+@[\w-]+\.[\w.-]+)")
NS = "{http://schemas.microsoft.com/win/2004/08/events/event}"


class NotReadOnly(Exception):
    pass


def _ro(argv: list) -> list:
    """The only door to the outside: refuses any command that could change a task or a log."""
    exe = Path(argv[0]).name.lower().removesuffix(".exe") if argv else ""
    low = [a.lower() for a in argv[1:]]
    if exe == "schtasks":
        if "/query" not in low or any(a in low for a in ("/create", "/change", "/run", "/end", "/delete")):
            raise NotReadOnly(f"refused: {' '.join(argv)}")
    elif exe == "wevtutil":
        if not low or low[0] not in ("qe", "query-events", "gl", "get-log"):
            raise NotReadOnly(f"refused: {' '.join(argv)}")
    else:
        raise NotReadOnly(f"refused: {exe!r} is not schtasks or wevtutil")
    return argv


def _run(argv: list) -> tuple[int, str]:
    try:
        r = subprocess.run(_ro(argv), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except FileNotFoundError:
        return 127, ""
    return r.returncode, r.stdout


def mask(s: str) -> str:
    return SECRET.sub(lambda m: f"<masked {len(m.group(0))}>", s)


def decode_result(raw: str) -> str:
    try:
        n = int(str(raw).strip(), 0) & 0xFFFFFFFF
    except ValueError:
        return f"UNKNOWN ({raw})"
    return f"{RESULTS.get(n, 'NONZERO')} (0x{n:X})"


def parse_csv(text: str) -> dict:
    rows = list(csv.DictReader(io.StringIO(text)))
    return rows[0] if rows else {}


def parse_xml(text: str) -> dict:
    out: dict = {}
    if not text.strip():
        return out
    root = ET.fromstring(text.encode("utf-16") if text.lstrip().startswith("<?xml") and "UTF-16" in text[:60]
                         else text.encode("utf-8"))
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("ExecutionTimeLimit", "WakeToRun", "StartWhenAvailable", "DisallowStartIfOnBatteries",
                   "StopIfGoingOnBatteries", "RunOnlyIfIdle", "LogonType", "MultipleInstancesPolicy", "Enabled",
                   "StartBoundary") and tag not in out:
            out[tag] = (el.text or "").strip()
    return out


def iso_hours(s: str) -> float | None:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m or s in ("", "PT0S"):
        return None
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 24 + h + mi / 60 + se / 3600


def parse_events(xml_stream: str) -> list:
    """wevtutil /f:xml prints <Event> elements back to back; returns [{time, provider, id, data}] (UTC)."""
    out = []
    for chunk in re.findall(r"<Event[ >].*?</Event>", xml_stream, re.S):
        try:
            ev = ET.fromstring(chunk)
        except ET.ParseError:
            continue
        sysel = ev.find(NS + "System")
        if sysel is None:
            continue
        prov = sysel.find(NS + "Provider")
        tc = sysel.find(NS + "TimeCreated")
        data = {d.get("Name") or "": (d.text or "") for d in ev.iter(NS + "Data")}
        out.append({"time": (tc.get("SystemTime") if tc is not None else "")[:26].rstrip("Z") + "Z",
                    "provider": prov.get("Name") if prov is not None else "",
                    "id": int(sysel.findtext(NS + "EventID") or 0), "data": data})
    return out


def parse_local(s: str) -> datetime | None:
    for fmt in ("%m/%d/%Y %I:%M:%S %p", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%m/%d/%Y %H:%M:%S"):
        try:
            return datetime.strptime(s.strip(), fmt).astimezone(timezone.utc)
        except ValueError:
            continue
    return None


def parse_utc(s: str) -> datetime:
    t = datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def transcript_hits(folder: Path, task: str) -> list:
    """Stream *.jsonl transcripts (and subagents) for tool calls that change or run/stop this task."""
    leaf = task.strip("\\").split("\\")[-1].lower()
    hits = []
    for f in sorted(folder.rglob("*.jsonl")):
        with open(f, encoding="utf-8", errors="replace") as fh:
            for n, raw in enumerate(fh, 1):
                if '"tool_use"' not in raw or leaf not in raw.lower():
                    continue
                try:
                    rec = json.loads(raw)
                except json.JSONDecodeError:
                    continue
                for b in (rec.get("message") or {}).get("content") or []:
                    cmd = (b.get("input") or {}).get("command") if isinstance(b, dict) else None
                    if isinstance(cmd, str) and leaf in cmd.lower() and TASK_VERBS.search(cmd):
                        m = TASK_VERBS.search(cmd)
                        verb = (m.group(2) or m.group(3) or "").upper()
                        hits.append({"file": f.name[:20], "line": n, "time": rec.get("timestamp", ""), "verb": verb,
                                     "cmd": mask(" ".join(cmd.split()))[:140]})
    return hits


def collect(task: str, since: datetime, until: datetime) -> dict:
    facts: dict = {"task": task}
    rc, out = _run(["schtasks", "/query", "/tn", task, "/v", "/fo", "csv"])
    facts["csv"] = out if rc == 0 else ""
    rc, out = _run(["schtasks", "/query", "/tn", task, "/xml"])
    facts["xml"] = out if rc == 0 else ""
    rc, out = _run(["wevtutil", "gl", "Microsoft-Windows-TaskScheduler/Operational"])
    facts["history_enabled"] = bool(re.search(r"enabled:\s*true", out, re.I))
    a, b = since.strftime("%Y-%m-%dT%H:%M:%S.000Z"), until.strftime("%Y-%m-%dT%H:%M:%S.999Z")
    tq = f"*[System[TimeCreated[@SystemTime>='{a}' and @SystemTime<='{b}']]]"
    facts["sched_xml"] = _run(["wevtutil", "qe", "Microsoft-Windows-TaskScheduler/Operational", f"/q:{tq}",
                               "/f:xml"])[1] if facts["history_enabled"] else ""
    ids = " or ".join(f"EventID={i}" for i in sorted({k[1] for k in POWER}))
    pq = f"*[System[({ids}) and TimeCreated[@SystemTime>='{a}' and @SystemTime<='{b}']]]"
    facts["power_xml"] = _run(["wevtutil", "qe", "System", f"/q:{pq}", "/f:xml"])[1]
    return facts


def diagnose(facts: dict, since: datetime, until: datetime, needs_hours: float | None = None,
             lock: dict | None = None) -> dict:
    row, xs = parse_csv(facts.get("csv", "")), parse_xml(facts.get("xml", ""))
    leaf = facts.get("task", "").strip("\\").split("\\")[-1]
    sched = [e for e in parse_events(facts.get("sched_xml", "")) if leaf.lower() in json.dumps(e["data"]).lower()]
    power = [dict(e, what=POWER[(e["provider"], e["id"])]) for e in parse_events(facts.get("power_xml", ""))
             if (e["provider"], e["id"]) in POWER]
    power.sort(key=lambda e: e["time"])
    why, verdict = [], ""
    if not row:
        return {"verdict": "NOT-REGISTERED", "why": [f"schtasks has no task {facts.get('task')!r}"], "row": {},
                "settings": xs, "sched": sched, "power": power}
    last = parse_local(row.get("Last Run Time", ""))
    result = decode_result(row.get("Last Result", ""))
    state = row.get("Scheduled Task State", "")
    if state.lower() == "disabled" or row.get("Status", "").lower() == "disabled":
        verdict = "DISABLED"
        why.append("the task is disabled; it cannot fire until someone enables it")
    elif row.get("Status", "").lower() == "running":
        verdict = "RUNNING"
    elif last and since <= last <= until:
        verdict = "RAN-OK" if result.startswith("SUCCESS") else "RAN-FAILED"
        why.append(f"last run {last:%Y-%m-%d %H:%M}Z result {result}")
    else:
        verdict = "NOT-RUN-IN-WINDOW"
        why.append(f"last run {row.get('Last Run Time')} is outside the window")
    if "CTRL-C" in result:
        why.append("0xC000013A: the console got Ctrl+C or was closed (a visible window closed by hand, a logoff, "
                   "or a parent killed); a hidden window or a log-only runner avoids it")
    if "TERMINATED" in result:
        why.append("terminated: by a user, or by the scheduler at the time limit")
    limit = iso_hours(xs.get("ExecutionTimeLimit", ""))
    if limit and needs_hours and needs_hours > limit:
        why.append(f"CAPACITY: the job needs about {needs_hours:g} h but the time limit is {limit:g} h - it will be "
                   "stopped every run")
    if xs.get("WakeToRun", "").lower() != "true":
        why.append("WakeToRun is false: a sleeping machine skips the slot")
    if xs.get("StartWhenAvailable", "").lower() != "true":
        why.append("StartWhenAvailable is false: a missed slot is not caught up later")
    if xs.get("LogonType") == "InteractiveToken" or "interactive" in row.get("Logon Mode", "").lower():
        why.append("interactive-only logon: the task runs only while the user is logged on")
    if xs.get("DisallowStartIfOnBatteries", "").lower() == "true":
        why.append("will not start on battery power")
    if not facts.get("history_enabled"):
        why.append("TaskScheduler/Operational history is DISABLED: no start/stop/timeout events exist to read "
                   "(enabling it is a write; this tool will not do it - ask Max)")
    for e in sched:
        name = SCHED_EVENTS.get(e["id"])
        if name in ("TIMED-OUT", "TERMINATED", "STOPPED-BY-USER", "SKIPPED-ALREADY-RUNNING",
                    "SKIPPED-USER-NOT-LOGGED-ON", "LAUNCH-FAILED", "ACTION-FAILED", "UPDATED", "REGISTERED",
                    "DELETED", "DISABLED", "RUN-BY-USER"):
            why.append(f"event {e['id']} {name} at {e['time']}")
    if verdict == "NOT-RUN-IN-WINDOW":
        asleep = [p for p in power if p["what"] in ("SLEEP", "SHUTDOWN", "SHUTDOWN-REQUESTED", "CRASH-REBOOT",
                                                    "UNEXPECTED-SHUTDOWN")]
        if asleep:
            why.append("the machine slept or shut down in the window: " +
                       ", ".join(f"{p['what']} {p['time'][:16]}" for p in asleep[:6]))
    if lock is not None:
        if lock.get("exists"):
            why.append(f"lock file present, age {lock['age_h']:.1f} h" +
                       (" - STALE if no run is active" if verdict != "RUNNING" else ""))
        else:
            why.append("no lock file")
    return {"verdict": verdict, "why": why, "row": {k: row.get(k) for k in ("Status", "Last Run Time", "Last Result",
            "Next Run Time", "Scheduled Task State", "Logon Mode")}, "result": result, "settings": xs,
            "sched": sched, "power": power}


def tail(path: Path, n: int = 15) -> list:
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.readlines()
    return [mask(x.rstrip("\r\n"))[:200] for x in lines[-n:]]


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="read-only scheduled task forensics")
    ap.add_argument("task", nargs="?")
    ap.add_argument("--hours", type=float, default=24)
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--log")
    ap.add_argument("--lock")
    ap.add_argument("--transcripts")
    ap.add_argument("--needs-hours", type=float)
    ap.add_argument("--facts")
    ap.add_argument("--dump-facts")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.task and not a.facts:
        print("bad args: give TASK or --facts", file=sys.stderr)
        return 2
    until = parse_utc(a.until) if a.until else datetime.now(timezone.utc)
    since = parse_utc(a.since) if a.since else until - timedelta(hours=a.hours)
    facts = json.loads(Path(a.facts).read_text(encoding="utf-8")) if a.facts else collect(a.task, since, until)
    if a.dump_facts:
        Path(a.dump_facts).write_text(json.dumps(facts), encoding="utf-8")
    lock = None
    if a.lock:
        p = Path(a.lock)
        lock = {"exists": p.exists(), "age_h": (datetime.now().timestamp() - p.stat().st_mtime) / 3600 if p.exists() else 0}
    d = diagnose(facts, since, until, a.needs_hours, lock)
    print(f"scheduled-run-forensics: {facts.get('task')}  window {since:%Y-%m-%d %H:%M}Z .. {until:%Y-%m-%d %H:%M}Z")
    print(f"  VERDICT {d['verdict']}")
    for k, v in d["row"].items():
        print(f"  {k}: {v}")
    if d.get("result"):
        print(f"  decoded result: {d['result']}")
    print("  settings: " + ", ".join(f"{k}={v}" for k, v in d["settings"].items()))
    for w in d["why"]:
        print(f"  - {w}")
    for p in d["power"]:
        print(f"  power {p['time'][:19]} {p['what']}")
    if a.log and Path(a.log).exists():
        print(f"  log tail ({a.log}):")
        for ln in tail(Path(a.log)):
            print("    " + ln)
    if a.transcripts:
        hits = transcript_hits(Path(a.transcripts), facts.get("task", ""))
        print(f"  transcript calls that changed/ran/stopped the task: {len(hits)}")
        for h in hits[-12:]:
            print(f"    {h['file']}:{h['line']} {h['time'][:19]} {h['verb']}  {h['cmd']}")
    return 0 if d["verdict"] in ("RAN-OK", "RUNNING") else 1


CSV_HDR = ('"HostName","TaskName","Next Run Time","Status","Logon Mode","Last Run Time","Last Result",'
           '"Scheduled Task State"\n')


def _csv(last: str, result: str, status: str = "Ready", state: str = "Enabled") -> str:
    return CSV_HDR + f'"PC","\\Nightly","10/17/2026 2:00:00 AM","{status}","Interactive only","{last}","{result}","{state}"\n'


XML = ("<Task><Settings><ExecutionTimeLimit>PT8H</ExecutionTimeLimit><WakeToRun>{w}</WakeToRun>"
       "<StartWhenAvailable>true</StartWhenAvailable></Settings><Principals><Principal><LogonType>InteractiveToken"
       "</LogonType></Principal></Principals></Task>")
EV = ("<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System><Provider Name='{p}'/>"
      "<EventID>{i}</EventID><TimeCreated SystemTime='{t}'/></System><EventData><Data Name='TaskName'>{n}</Data>"
      "</EventData></Event>")


def _selftest() -> int:
    ok = {}
    since, until = parse_utc("2026-10-15T00:00:00Z"), parse_utc("2026-10-17T00:00:00Z")
    local_last = datetime(2026, 10, 16, 2, 0, 0).strftime("%m/%d/%Y %I:%M:%S %p")
    for argv in (["schtasks", "/run", "/tn", "X"], ["schtasks", "/query", "/tn", "X", "/run"], ["schtasks", "/query", "/end"], ["schtasks", "/create"],
                 ["schtasks.exe", "/change", "/query"], ["wevtutil", "sl", "Log", "/e:true"], ["powershell", "x"],
                 ["schtasks", "/delete", "/tn", "X", "/f"]):
        try:
            _ro(argv)
            ok[f"guard refuses {' '.join(argv)}"] = False
        except NotReadOnly:
            ok[f"guard refuses {' '.join(argv)}"] = True
    ok["guard lets schtasks /query and wevtutil qe through"] = bool(_ro(["schtasks", "/query", "/tn", "X"])) and \
        bool(_ro(["wevtutil", "qe", "System"]))
    ok["0xC000013A decodes from the signed form"] = decode_result("-1073741510").startswith("CTRL-C")
    ok["0 decodes SUCCESS"] = decode_result("0").startswith("SUCCESS")
    ok["PT8H is 8 hours"] = iso_hours("PT8H") == 8 and iso_hours("P1DT2H30M") == 26.5
    f = {"task": "\\Nightly", "csv": _csv(local_last, "-1073741510"), "xml": XML.format(w="true"),
         "history_enabled": False, "sched_xml": "", "power_xml": ""}
    d = diagnose(f, since, until, needs_hours=15)
    ok["a ctrl-c result in the window is RAN-FAILED"] = d["verdict"] == "RAN-FAILED"
    ok["capacity is flagged when the job needs more than the limit"] = any("CAPACITY" in w for w in d["why"])
    ok["a disabled history log is reported, not enabled"] = any("DISABLED" in w for w in d["why"])
    d = diagnose(dict(f, csv=_csv(local_last, "0")), since, until)
    ok["result 0 in the window is RAN-OK"] = d["verdict"] == "RAN-OK"
    d = diagnose(dict(f, csv=_csv("10/01/2026 2:00:00 AM", "0")), since, until)
    ok["an old last run is NOT-RUN-IN-WINDOW"] = d["verdict"] == "NOT-RUN-IN-WINDOW"
    d = diagnose(dict(f, csv=_csv(local_last, "0", status="Disabled", state="Disabled")), since, until)
    ok["a disabled task is DISABLED"] = d["verdict"] == "DISABLED"
    ok["no csv row is NOT-REGISTERED"] = diagnose(dict(f, csv=""), since, until)["verdict"] == "NOT-REGISTERED"
    pw = EV.format(p="Microsoft-Windows-Kernel-Power", i=42, t="2026-10-16T05:00:00.0Z", n="") + \
        EV.format(p="Microsoft-Windows-Kernel-General", i=1, t="2026-10-16T05:01:00.0Z", n="")
    d = diagnose(dict(f, csv=_csv("10/01/2026 2:00:00 AM", "0"), xml=XML.format(w="false"), power_xml=pw), since, until)
    ok["sleep in the window explains a missed run"] = any("slept" in w for w in d["why"])
    ok["WakeToRun false is called out"] = any("WakeToRun" in w for w in d["why"])
    ok["event id 1 from another provider is not a wake"] = len(d["power"]) == 1
    sx = EV.format(p="Microsoft-Windows-TaskScheduler", i=329, t="2026-10-16T10:00:00.0Z", n="\\Nightly") + \
        EV.format(p="Microsoft-Windows-TaskScheduler", i=329, t="2026-10-16T10:00:00.0Z", n="\\Other")
    d = diagnose(dict(f, history_enabled=True, sched_xml=sx), since, until)
    ok["a timeout event for this task is listed, another task's is not"] = \
        sum("TIMED-OUT" in w for w in d["why"]) == 1
    with tempfile.TemporaryDirectory() as td:
        t = Path(td) / "s1.jsonl"
        recs = [{"type": "assistant", "timestamp": "2026-10-16T07:00:00Z", "message": {"content": [
                    {"type": "tool_use", "input": {"command": 'schtasks /end /tn "\\Nightly"'}}]}},
                {"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "input": {"command": "schtasks /query /tn Nightly /v"}}]}},
                {"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "input": {"command": "Register-ScheduledTask -TaskName Nightly"}}]}}]
        t.write_text("\n".join(json.dumps(r) for r in recs) + "\n", encoding="utf-8")
        h = transcript_hits(Path(td), "\\Nightly")
        ok["transcript calls that end/register the task are found, a query is not"] = \
            [x["verb"] for x in h] == ["END", "REGISTER"] and h[0]["line"] == 1
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
