"""roster - list the Claude Code sessions on this PC with their names, last activity and resume command, and say
which one holds the pen (backs the session-roster skill, candidate #62).

Reads each top-level transcript <projects>/<project>/<session-id>.jsonl (subagent transcripts in sub-folders are
skipped). Only the first 64 KB and the last 1 MB of each file are read, so a 200 MB transcript costs nothing. From
them: the newest custom-title / agent-name / ai-title, the working folder (cwd), the last timestamp. Status:
ACTIVE (written in the last --active-min minutes, default 10), RECENT (within --hours, default 24), else IDLE.
With --pen-chain (the writer.chain.jsonl), the open claim's label is matched to session names (first word of the
label, e.g. "max-a1"); the chain's hashes are NOT verified here - `python -m tv_core.writer status` is the authority.

    python roster.py [--projects DIR] [--hours 24] [--all] [--find TEXT] [--pen-chain PATH] [--json]
    python roster.py --selftest
Prints one row per session and `cd "<cwd>"; claude --resume <id>` for each. Exit 0. Reads only. Stdlib only.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

HEAD, TAIL = 64 * 1024, 1024 * 1024
FIELDS = {"custom-title": "customTitle", "agent-name": "agentName", "ai-title": "aiTitle"}


def _chunks(p: Path) -> list:
    size = p.stat().st_size
    with p.open("rb") as f:
        head = f.read(HEAD)
        if size <= HEAD:
            return [head]
        f.seek(max(HEAD, size - TAIL))
        tail = f.read()
    return [head, tail]


def _records(chunk: bytes):
    for line in chunk.decode("utf-8", "replace").splitlines():
        if line.startswith("{") and line.endswith("}"):
            try:
                yield json.loads(line)
            except ValueError:
                continue


def session_info(p: Path) -> dict:
    info = {"id": p.stem, "project": p.parent.name, "path": str(p), "mtime": p.stat().st_mtime,
            "custom-title": "", "agent-name": "", "ai-title": "", "cwd": "", "last": ""}
    for chunk in _chunks(p):
        for r in _records(chunk):
            k = r.get("type")
            if k in FIELDS and r.get(FIELDS[k]):
                info[k] = str(r[FIELDS[k]])
            if r.get("cwd"):
                info["cwd"] = str(r["cwd"])
            if r.get("timestamp"):
                info["last"] = max(info["last"], str(r["timestamp"]))
                if k in ("user", "assistant") or (k == "attachment" and isinstance(r.get("attachment"), dict)
                                                  and r["attachment"].get("type") == "queued_command"):
                    # a queued_command is a prompt typed while Claude worked (2026-10-27: was not counted)
                    info["last_msg"] = max(info.get("last_msg", ""), str(r["timestamp"]))
    info["name"] = info["custom-title"] or info["agent-name"] or info["ai-title"] or "(untitled)"
    return info


def _epoch(ts: str) -> float:
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def live_pids(sessions_dir: Path) -> dict:
    """sessionId -> pid from ~/.claude/sessions/<pid>.json (the *.key files there are never read)."""
    out = {}
    for f in sessions_dir.glob("*.json") if sessions_dir.is_dir() else []:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            out[str(d["sessionId"])] = int(d["pid"])
        except (ValueError, KeyError, OSError):
            continue
    return out


def parent_map() -> dict:
    """pid -> parent pid for every process (Windows CIM; {} elsewhere or on failure)."""
    import subprocess
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process | % { \"$($_.ProcessId) $($_.ParentProcessId)\" }"],
                             capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    m = {}
    for line in out.split("\n"):
        parts = line.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            m[int(parts[0])] = int(parts[1])
    return m


def own_chain(start: int, parents: dict) -> set:
    seen, p = set(), start
    while p and p not in seen:
        seen.add(p)
        p = parents.get(p, 0)
    return seen


def idle_plan(rows: list, pids: dict, spare: set) -> list:
    """IDLE sessions (by last message) that still have a live process, minus this session's own process chain."""
    return [dict(s, pid=pids[s["id"]]) for s in rows
            if s["status"] == "IDLE" and s["id"] in pids and pids[s["id"]] not in spare]


def pen_holder(chain: Path) -> dict | None:
    """The open claim by tv_core.writer's rule: CLAIM opens, RELEASE closes, OVERRIDE opens unless action=release."""
    holder = None
    for line in chain.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        k = e.get("kind")
        if k == "CLAIM":
            holder = e
        elif k == "OVERRIDE":
            holder = None if e.get("body", {}).get("action") == "release" else e
        elif k == "RELEASE":
            holder = None
    return holder


def roster(projects: Path, hours: float = 24, active_min: float = 10, show_all: bool = False, find: str = "",
           chain: Path | None = None, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    rows = []
    for proj in sorted(d for d in projects.iterdir() if d.is_dir()) if projects.is_dir() else []:
        for p in sorted(proj.glob("*.jsonl")):
            age = now - p.stat().st_mtime
            if not show_all and age > hours * 3600:
                continue
            s = session_info(p)
            # The last user/assistant message is the clock; the file's mtime moves on non-message writes
            # (b0f113f4, 2026-10-26: mtime a minute old, last message a day old).
            msg_age = now - _epoch(s.get("last_msg", "")) if s.get("last_msg") else age
            s["age_s"] = msg_age
            s["status"] = "ACTIVE" if msg_age <= active_min * 60 else ("RECENT" if msg_age <= hours * 3600 else "IDLE")
            s["resume"] = (f'cd "{s["cwd"]}"; ' if s["cwd"] else "") + f"claude --resume {s['id']}"
            hay = " ".join([s["name"], s["agent-name"], s["ai-title"], s["custom-title"], s["id"], s["cwd"]]).lower()
            if find and find.lower() not in hay:
                continue
            rows.append(s)
    rows.sort(key=lambda s: -s["mtime"])
    pen = None
    if chain is not None and chain.is_file():
        h = pen_holder(chain)
        if h is None:
            pen = {"held": False}
        else:
            label = str(h.get("body", {}).get("label", ""))
            first = (re.split(r"\s+", label.strip()) or [""])[0].lower()
            match = [s["id"] for s in rows if first and first in " ".join(
                [s["name"], s["agent-name"], s["ai-title"], s["custom-title"]]).lower()]
            pen = {"held": True, "label": label, "since": h.get("time_utc", ""), "pid": h.get("body", {}).get("pid"),
                   "sessions": match}
    return {"sessions": rows, "pen": pen}


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        proj = t / "projects" / "D--proj"
        (proj / "sub").mkdir(parents=True)
        now = time.time()

        def mk(sid, lines, age):
            p = proj / f"{sid}.jsonl"
            p.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
            os.utime(p, (now - age, now - age))
            return p

        mk("aaaa", [{"type": "ai-title", "aiTitle": "first title"}, {"cwd": "D:\\proj", "timestamp": "2026-10-16T01:00:00Z"},
                    {"type": "agent-name", "agentName": "max-a1"}], 60)
        big = [{"type": "ai-title", "aiTitle": "old title"}] + [{"type": "x", "pad": "y" * 900}] * 1400 + \
              [{"type": "ai-title", "aiTitle": "new title"}, {"cwd": "D:\\proj\\tv-screener", "timestamp": "2026-10-16T02:00:00Z"}]
        mk("bbbb", big, 3600 * 3)
        mk("cccc", [{"type": "custom-title", "customTitle": "old run"}], 3600 * 72)
        (proj / "sub" / "agent.jsonl").write_text("{}\n", encoding="utf-8")
        (proj / "dddd.jsonl").write_text('{"type": "ai-title", "aiTitle": "half', encoding="utf-8")
        chain = t / "writer.chain.jsonl"
        chain.write_text("\n".join(json.dumps(e) for e in [
            {"kind": "CLAIM", "body": {"label": "autotrade-ba land w5", "pid": 1}, "time_utc": "2026-10-15T01:00:00Z"},
            {"kind": "RELEASE", "body": {"label": "autotrade-ba land w5"}},
            {"kind": "CLAIM", "body": {"label": "max-a1 land E81", "pid": 1688}, "time_utc": "2026-10-16T03:40:00Z"}]) + "\n",
            encoding="utf-8")
        r = roster(t / "projects", chain=chain, now=now)
        ids = [s["id"] for s in r["sessions"]]
        ok["recent sessions listed newest first; >24h and subagent folders skipped"] = ids[:2] == ["dddd", "aaaa"] \
            and "cccc" not in ids and "agent" not in ids and "bbbb" in ids
        a = next(s for s in r["sessions"] if s["id"] == "aaaa")
        ok["agent-name preferred over ai-title; ACTIVE; resume command with cwd"] = a["name"] == "max-a1" and \
            a["status"] == "ACTIVE" and a["resume"] == 'cd "D:\\proj"; claude --resume aaaa'
        b = next(s for s in r["sessions"] if s["id"] == "bbbb")
        ok["big transcript: newest title from the tail, cwd from the tail"] = b["ai-title"] == "new title" and \
            b["cwd"].endswith("tv-screener") and b["status"] == "RECENT"
        ok["truncated last line does not crash"] = next(s for s in r["sessions"] if s["id"] == "dddd")["name"] == "(untitled)"
        ok["pen holder = last open claim, matched to the max-a1 session"] = r["pen"]["held"] and \
            r["pen"]["label"] == "max-a1 land E81" and r["pen"]["sessions"] == ["aaaa"]
        ok["big transcript: only head + tail bytes are read"] = sum(len(c) for c in _chunks(proj / "bbbb.jsonl")) <= HEAD + TAIL
        with chain.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "RELEASE", "body": {"label": "max-a1 land E81"}}) + "\n")
        ok["a RELEASE frees the pen"] = roster(t / "projects", chain=chain, now=now)["pen"] == {"held": False}
        with chain.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": "CLAIM", "body": {"label": "x", "pid": 2}}) + "\n")
            f.write(json.dumps({"kind": "OVERRIDE", "body": {"action": "release", "by": "Max"}}) + "\n")
        ok["forced release (OVERRIDE action=release) frees the pen"] = roster(t / "projects", chain=chain, now=now)["pen"] == {"held": False}
        stamp = dt.datetime.fromtimestamp(now - 3600 * 30, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        mk("eeee", [{"type": "user", "timestamp": stamp}, {"type": "file-history-snapshot"}], 30)
        e = next(s for s in roster(t / "projects", now=now)["sessions"] if s["id"] == "eeee")
        ok["status by last message, not mtime (fresh file, 30h-old message = IDLE)"] = e["status"] == "IDLE"
        fresh = dt.datetime.fromtimestamp(now - 60, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        mk("ffff", [{"type": "user", "timestamp": stamp}, {"type": "attachment", "timestamp": fresh, "attachment": {
            "type": "queued_command", "prompt": "also this", "commandMode": "prompt"}}], 30)
        ok["a prompt typed while Claude worked counts as the last message"] = \
            session_info(next((t / "projects").rglob("ffff.jsonl"))).get("last_msg") == fresh
        sd = t / "sessions"
        sd.mkdir()
        (sd / "77.json").write_text(json.dumps({"pid": 77, "sessionId": "eeee"}), encoding="utf-8")
        (sd / "77.abc.key").write_text("never read", encoding="utf-8")
        rows = roster(t / "projects", show_all=True, now=now)["sessions"]
        ok["idle plan names the idle live session and spares the own process chain"] = \
            [s["pid"] for s in idle_plan(rows, live_pids(sd), set())] == [77] and \
            idle_plan(rows, live_pids(sd), own_chain(5, {5: 77, 77: 1})) == []
        ok["--all includes the old session; --find filters"] = "cccc" in [s["id"] for s in roster(t / "projects", show_all=True, now=now)["sessions"]] \
            and [s["id"] for s in roster(t / "projects", find="tv-screener", now=now)["sessions"]] == ["bbbb"]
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
    a = {"projects": str(Path.home() / ".claude" / "projects"), "hours": "24", "find": "", "pen-chain": "",
         "active-min": "10"}
    show_all = as_json = plan = False
    it = iter(argv)
    for x in it:
        if x[2:] in a:
            a[x[2:]] = next(it, "")
        elif x == "--all":
            show_all = True
        elif x == "--idle-plan":
            plan = show_all = True
        elif x == "--json":
            as_json = True
        else:
            print(f"unknown argument {x}", file=sys.stderr)
            return 2
    r = roster(Path(a["projects"]), float(a["hours"]), float(a["active-min"]), show_all, a["find"],
               Path(a["pen-chain"]) if a["pen-chain"] else None)
    if plan:
        spare = own_chain(os.getpid(), parent_map())
        todo = idle_plan(r["sessions"], live_pids(Path(a["projects"]).parent / "sessions"), spare)
        for s in todo:
            print(f"IDLE {s['age_s'] / 3600:.0f}h since last message  pid {s['pid']}  {s['id'][:8]}  {s['name'][:50]}")
        print(f"{len(todo)} idle live session(s); own chain spared: {sorted(spare)}")
        if todo:
            print("close (after Max says so; open steps first, session-undertaker): Stop-Process -Id "
                  + ",".join(str(s["pid"]) for s in todo) + " -Confirm:$false")
        return 0
    if as_json:
        print(json.dumps(r, indent=1))
        return 0
    for s in r["sessions"]:
        when = dt.datetime.fromtimestamp(s["mtime"]).strftime("%m-%d %H:%M")
        print(f"{s['status']:<6} {when}  {s['id'][:8]}  {s['name'][:50]:<50}  {s['project']}")
        print(f"         {s['resume']}")
    p = r["pen"]
    if p is not None:
        if not p["held"]:
            print("PEN: free")
        else:
            who = ", ".join(x[:8] for x in p["sessions"]) or "no session name matches - ask on #41"
            print(f"PEN: held by {p['label']!r} since {p['since']} (pid {p['pid']}) -> session {who}")
            print("     (never force-release; writer-pen)")
    print(f"{len(r['sessions'])} session(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
