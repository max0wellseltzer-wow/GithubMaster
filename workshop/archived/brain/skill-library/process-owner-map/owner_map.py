"""owner_map - which python (or any) processes are running, how much memory each holds, and WHO OWNS each one.

Owner, decided by walking the parent chain (pid reuse is caught: a "parent" created after its child is not its
parent):
  PEN-HOLDER      the process, or an ancestor, is the pid of the open writer-pen claim (--pen-chain or --pen-pid)
  SCHEDULED-TASK  an ancestor is the Task Scheduler (svchost ... -s Schedule, taskeng.exe, taskhostw.exe)
  SESSION:<pid>   an ancestor is a Claude Code session (claude.exe, or node/bun whose command line says claude)
  ORPHAN          the parent is gone (or its pid was reused): nobody will wait for or clean up this process
  OTHER:<name>    anything else (an IDE, a terminal Max opened, a service)

    python owner_map.py [--match NAME_REGEX] [--cmd CMDLINE_REGEX] [--all] [--pen-chain WRITER_CHAIN | --pen-pid N] [--json]
    python owner_map.py --from snapshot.json [...]      # offline: {"procs": [...], "free_kb": n, "total_kb": n}
    python owner_map.py --save snapshot.json            # write the live snapshot for later (process-owner-map)
    python owner_map.py --selftest

Live data on Windows comes from Get-CimInstance Win32_Process / Win32_OperatingSystem (read-only queries); elsewhere
from `ps`. Command lines are masked (key shapes, e-mail addresses, KEY=value values). This tool NEVER ends, signals
or changes a process - the selftest proves the source holds no process-ending call. Exit 0, 2 bad args.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16}|\b[PA]K[A-Z0-9]{16,}\b"
                    r"|[\w.+-]+@[\w-]+\.[A-Za-z]{2,}[\w.-]*)")
ASSIGN = re.compile(r"(?i)\b([A-Z0-9_]*(?:KEY|SECRET|TOKEN|PASSWORD)[A-Z0-9_]*)(\s*[=:]\s*['\"]?)([^\s'\"]{6,})")
PS = ("$p = Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,CommandLine,WorkingSetSize,"
      "@{n='Created';e={if($_.CreationDate){$_.CreationDate.ToUniversalTime().ToString('o')}else{''}}};"
      "$o = Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory,TotalVisibleMemorySize;"
      "@{procs=$p; os=$o} | ConvertTo-Json -Compress -Depth 3")


def mask(s: str) -> str:
    s = ASSIGN.sub(lambda m: f"{m.group(1)}{m.group(2)}<masked {len(m.group(3))}>", s or "")
    return SECRET.sub(lambda m: f"<masked {len(m.group(0))}>", s)


def live() -> dict:
    if os.name == "nt":
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=120)
        d = json.loads(r.stdout)
        procs = [{"pid": int(p["ProcessId"]), "ppid": int(p["ParentProcessId"] or 0), "name": p.get("Name") or "",
                  "cmd": p.get("CommandLine") or "", "rss_kb": int(p.get("WorkingSetSize") or 0) // 1024,
                  "created": p.get("Created") or ""} for p in d["procs"]]
        return {"procs": procs, "free_kb": int(d["os"]["FreePhysicalMemory"]),
                "total_kb": int(d["os"]["TotalVisibleMemorySize"])}
    out = subprocess.run(["ps", "-eo", "pid=,ppid=,rss=,lstart=,args="], capture_output=True, text=True).stdout
    procs = []
    for ln in out.splitlines():
        f = ln.split(None, 8)
        if len(f) >= 9:
            procs.append({"pid": int(f[0]), "ppid": int(f[1]), "rss_kb": int(f[2]), "created": " ".join(f[3:8]),
                          "cmd": f[8], "name": Path(f[8].split()[0]).name})
    mem = {}
    try:
        for ln in Path("/proc/meminfo").read_text().splitlines():
            k, v = ln.split(":", 1)
            mem[k] = int(v.split()[0])
    except OSError:
        pass
    return {"procs": procs, "free_kb": mem.get("MemAvailable", 0), "total_kb": mem.get("MemTotal", 0)}


def pen_pid_from_chain(path: Path) -> int | None:
    """pid of the open claim (CLAIM / forced OVERRIDE not followed by RELEASE) on a writer chain; read-only."""
    holder = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            try:
                e = json.loads(ln)
            except json.JSONDecodeError:
                continue
            k = e.get("kind")
            if k == "CLAIM":
                holder = e
            elif k == "OVERRIDE":
                holder = None if (e.get("body") or {}).get("action") == "release" else e
            elif k == "RELEASE":
                holder = None
    try:
        return int(holder["body"]["pid"]) if holder else None
    except (KeyError, TypeError, ValueError):
        return None


def _is_sched(p: dict) -> bool:
    n, c = p["name"].lower(), (p.get("cmd") or "").lower()
    return n in ("taskeng.exe", "taskhostw.exe") or (n == "svchost.exe" and re.search(r"-s\s+schedule\b", c) is not None)


def _is_session(p: dict) -> bool:
    n, c = p["name"].lower(), (p.get("cmd") or "").lower()
    return n in ("claude.exe", "claude") or (n.startswith(("node", "bun")) and "claude" in c)


def ancestors(p: dict, by_pid: dict) -> tuple[list, bool]:
    """-> (ancestor chain nearest first, orphan?)."""
    chain, cur, seen = [], p, {p["pid"]}
    while cur["ppid"] and cur["ppid"] not in seen:
        par = by_pid.get(cur["ppid"])
        if par is None or (par.get("created") and cur.get("created") and par["created"] > cur["created"]):
            return chain, cur is p          # parent gone (or pid reused) - orphan only if it is OUR parent
        chain.append(par)
        seen.add(par["pid"])
        cur = par
    return chain, False


def owner(p: dict, by_pid: dict, pen_pid: int | None = None) -> str:
    chain, orphan = ancestors(p, by_pid)
    if pen_pid is not None and (p["pid"] == pen_pid or any(a["pid"] == pen_pid for a in chain)):
        return "PEN-HOLDER"
    if _is_session(p):                      # a session's own process belongs to itself (live run 2026-10-16:
        return f"SESSION:{p['pid']}"        # without this the claude processes showed up as OTHER:cmd.exe)
    for a in chain:
        if _is_sched(a):
            return "SCHEDULED-TASK"
        if _is_session(a):
            return f"SESSION:{a['pid']}"
    if orphan:
        return "ORPHAN"
    top = [a for a in chain if a["name"].lower() not in ("explorer.exe", "services.exe", "wininit.exe", "init",
                                                          "systemd", "system")]
    return "OTHER:" + (top[-1]["name"] if top else (chain[0]["name"] if chain else "?"))


def report(snap: dict, match: str | None, pen_pid: int | None, cmd: str | None = None) -> dict:
    by_pid = {p["pid"]: p for p in snap["procs"]}
    rx = re.compile(match, re.I) if match else None
    cx = re.compile(cmd, re.I) if cmd else None
    rows = []
    for p in snap["procs"]:
        if (rx and not rx.search(p["name"])) or (cx and not cx.search(p.get("cmd") or "")):
            continue
        rows.append({**p, "owner": owner(p, by_pid, pen_pid), "cmd": mask(p.get("cmd") or "")})
    rows.sort(key=lambda r: -r["rss_kb"])
    per: dict = {}
    for r in rows:
        k = r["owner"]
        n, kb = per.get(k, (0, 0))
        per[k] = (n + 1, kb + r["rss_kb"])
    return {"rows": rows, "per_owner": per, "free_kb": snap.get("free_kb", 0), "total_kb": snap.get("total_kb", 0)}


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="map running processes to their owners (never kills)")
    ap.add_argument("--match", default="python")
    ap.add_argument("--cmd", help="regex the command line must match")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--pen-chain")
    ap.add_argument("--pen-pid", type=int)
    ap.add_argument("--from", dest="src")
    ap.add_argument("--save")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    try:
        snap = json.loads(Path(a.src).read_text(encoding="utf-8")) if a.src else live()
    except (OSError, ValueError, KeyError) as ex:
        print(f"bad input: {ex}", file=sys.stderr)
        return 2
    if a.save:
        Path(a.save).write_text(json.dumps({**snap, "procs": [{**p, "cmd": mask(p.get("cmd") or "")}
                                                               for p in snap["procs"]]}), encoding="utf-8")
    pen = a.pen_pid if a.pen_pid is not None else (pen_pid_from_chain(Path(a.pen_chain)) if a.pen_chain else None)
    rep = report(snap, None if a.all else a.match, pen, a.cmd)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False))
        return 0
    fr, tot = rep["free_kb"] / 1024, rep["total_kb"] / 1024
    print(f"process-owner-map: free RAM {fr:.0f} MB of {tot:.0f} MB ({100 * fr / tot if tot else 0:.0f}%)"
          f"   pen pid: {pen if pen is not None else 'none'}")
    print(f"  {'pid':>6} {'ppid':>6} {'MB':>6}  {'started (UTC)':19}  {'owner':16}  command")
    for r in rep["rows"]:
        print(f"  {r['pid']:>6} {r['ppid']:>6} {r['rss_kb'] / 1024:6.0f}  {str(r['created'])[:19]:19}  "
              f"{r['owner']:16}  {r['cmd'][:110]}")
    for k, (n, kb) in sorted(rep["per_owner"].items(), key=lambda kv: -kv[1][1]):
        print(f"  owner {k:22s} {n:3d} processes {kb / 1024:7.0f} MB")
    return 0


def _selftest() -> int:
    ok = {}
    P = lambda pid, ppid, name, cmd="", kb=50000, t="2026-10-16T01:00:00": \
        {"pid": pid, "ppid": ppid, "name": name, "cmd": cmd, "rss_kb": kb, "created": t}
    procs = [P(4, 0, "System"), P(700, 4, "services.exe"),
             P(1200, 700, "svchost.exe", "C:\\Windows\\system32\\svchost.exe -k netsvcs -p -s Schedule"),
             P(2000, 1200, "powershell.exe", "powershell -Command nightly"),
             P(2100, 2000, "python.exe", "python -m tv_screener.refresh_cache", 900000),
             P(3000, 1, "explorer.exe"), P(3100, 3000, "claude.exe", "claude"),
             P(3200, 3100, "bash.exe", "bash -c python x"),
             P(3300, 3200, "python.exe", "python build.py --token ghp_" + "A" * 30, 120000),
             P(3400, 3100, "python.exe", "python -m pen_holder_job", 80000),
             P(3500, 9999, "python.exe", "python forgotten.py", 60000),
             P(3600, 3700, "python.exe", "python reused_parent.py", 40000, "2026-10-16T01:00:00"),
             P(3700, 3000, "cmd.exe", "cmd", 1000, "2026-10-16T02:00:00"),
             P(3800, 3000, "Code.exe", "code"), P(3900, 3800, "python.exe", "python lsp.py", 70000)]
    snap = {"procs": procs, "free_kb": 400 * 1024, "total_kb": 4000 * 1024}
    rep = report(snap, "python", 3400)
    own = {r["pid"]: r["owner"] for r in rep["rows"]}
    ok["a python under the Schedule svchost is SCHEDULED-TASK"] = own[2100] == "SCHEDULED-TASK"
    ok["a python under claude.exe is SESSION:<claude pid>"] = own[3300] == "SESSION:3100"
    ok["the pen pid wins over the session"] = own[3400] == "PEN-HOLDER"
    ok["a dead parent is ORPHAN"] = own[3500] == "ORPHAN"
    ok["a parent created after the child (pid reuse) is ORPHAN"] = own[3600] == "ORPHAN"
    ok["an IDE child is OTHER:Code.exe"] = own[3900] == "OTHER:Code.exe"
    ok["--match keeps only python rows"] = len(rep["rows"]) == 6
    ok["--match reads the process name, not the command line"] = len(report(snap, "bash", None)["rows"]) == 1
    ok["--cmd filters on the command line"] = [r["pid"] for r in report(snap, "python", None, "refresh")["rows"]] == [2100]
    ok["rows sort by memory, largest first"] = rep["rows"][0]["pid"] == 2100
    ok["a token in a command line is masked"] = all("AAAAAAAA" not in r["cmd"] for r in rep["rows"])
    ok["per-owner totals add up"] = sum(n for n, _ in rep["per_owner"].values()) == 6
    ok["a session's own process is SESSION:<its pid>, not its launcher"] = \
        owner(procs[6], {p["pid"]: p for p in procs}) == "SESSION:3100"
    ok["a cycle in parent pids does not hang"] = owner(P(1, 2, "a"), {1: P(1, 2, "a"), 2: P(2, 1, "b")}) == "OTHER:b"
    with tempfile.TemporaryDirectory() as td:
        ch = Path(td) / "writer.chain.jsonl"
        ch.write_text("\n".join(json.dumps(e) for e in [
            {"kind": "CLAIM", "body": {"pid": 11}}, {"kind": "RELEASE", "body": {}},
            {"kind": "CLAIM", "body": {"pid": 22}}]) + "\n", encoding="utf-8")
        ok["the open claim's pid is read from the writer chain"] = pen_pid_from_chain(ch) == 22
        ch.write_text(ch.read_text(encoding="utf-8") + json.dumps({"kind": "RELEASE", "body": {}}) + "\n",
                      encoding="utf-8")
        ok["a released pen has no pid"] = pen_pid_from_chain(ch) is None
    src = Path(__file__).read_text(encoding="utf-8")
    banned = ["task" + "kill", "os." + "kill(", "Stop-" + "Process", ".termin" + "ate(", "send_" + "signal", "kill" + "pg"]
    ok["the source holds no process-ending call"] = not any(b in src for b in banned)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
