"""chain_window - who else wrote to the shared chains while my check ran (read-only).

A long check (check_all, one project's pytest) that runs while other sessions are active can fail with
"a test wrote to the real shared chains: [...writer.chain.jsonl]" although no test wrote anything: a peer's pen
claim/release landed inside the session-scope guard's window. This tool lists every chain entry inside a time
window, marks each MINE or FOREIGN by label, and - given the pytest log - judges the guard failure.

    python chain_window.py snapshot <shared dir> > before.json          # heads of every *.chain.jsonl
    python chain_window.py diff before.json <shared dir>                 # which chains moved since, and the new entries
    python chain_window.py window <shared dir> --since T0 --until T1 [--mine LABEL ...] [--log pytest.log]
    python chain_window.py --selftest

window exit codes: 0 CLEAN (no foreign entry), 3 FOREIGN entries in the window (no log given),
4 CONCURRENCY_ARTIFACT (every chain the guard names had a foreign entry in the window: rerun that project
holding the pen), 5 REAL_FAULT (a chain the guard names had NO foreign entry: a test really wrote), 2 bad args.
It never writes to the chains and never calls the pen.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

GUARD_RE = re.compile(r"a test wrote to the real shared chains:\s*\[([^\]]*)\]")


def parse_time(s: str) -> datetime:
    s = s.strip().replace("Z", "+00:00")
    t = datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def read_chain(path: Path) -> list:
    """Every parseable record; a torn last line (a writer mid-append) is skipped, not fatal."""
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def chains(where: Path) -> list:
    where = Path(where)
    return sorted(where.glob("*.chain.jsonl")) if where.is_dir() else [where]


def who(rec: dict) -> str:
    b = rec.get("body") or {}
    return str(b.get("label") or b.get("by") or b.get("project") or b.get("run_id") or "")


def snapshot(where: Path) -> dict:
    snap = {}
    for p in chains(where):
        recs = read_chain(p)
        last = recs[-1] if recs else {}
        snap[p.name] = {"records": len(recs), "size": p.stat().st_size,
                        "last_seq": last.get("seq"), "last_hash": last.get("hash")}
    return snap


def diff(before: dict, where: Path) -> dict:
    moved = {}
    for p in chains(where):
        recs = read_chain(p)
        n0 = (before.get(p.name) or {}).get("records", 0)
        if len(recs) != n0:
            moved[p.name] = recs[n0:] if len(recs) > n0 else [{"note": f"chain SHRANK {n0} -> {len(recs)}"}]
    return moved


def window(where: Path, since: datetime, until: datetime, mine: list) -> list:
    rows = []
    for p in chains(where):
        for r in read_chain(p):
            try:
                t = parse_time(r.get("time_utc", ""))
            except ValueError:
                continue
            if since <= t <= until:
                label = who(r)
                is_mine = bool(mine) and any(m.lower() in label.lower() for m in mine)
                rows.append({"chain": p.name, "seq": r.get("seq"), "kind": r.get("kind"), "time_utc": r.get("time_utc"),
                             "label": label, "pid": (r.get("body") or {}).get("pid"),
                             "owner": "MINE" if is_mine else "FOREIGN"})
    rows.sort(key=lambda x: x["time_utc"] or "")
    return rows


def guard_chains(log_text: str) -> list:
    """Chain file names the session guard says changed (basename only, any slash style, any quoting)."""
    names = []
    for m in GUARD_RE.finditer(log_text):
        for part in m.group(1).split(","):
            part = part.strip().strip("'\"").replace("\\\\", "\\")
            if part:
                names.append(re.split(r"[\\/]", part)[-1])
    return sorted(set(names))


def read_log(path: Path) -> str:
    raw = Path(path).read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", errors="replace")
    return raw.decode("utf-8", errors="replace")


def verdict(rows: list, named: list | None) -> tuple:
    foreign = {r["chain"] for r in rows if r["owner"] == "FOREIGN"}
    if named is None:
        return ("FOREIGN", 3) if foreign else ("CLEAN", 0)
    if not named:
        return ("NO_GUARD_FAILURE_IN_LOG", 3 if foreign else 0)
    unexplained = [c for c in named if c not in foreign]
    if unexplained:
        return (f"REAL_FAULT (no foreign entry explains {', '.join(unexplained)})", 5)
    return ("CONCURRENCY_ARTIFACT (rerun this project holding the pen)", 4)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(prog="chain_window")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("where")
    d = sub.add_parser("diff")
    d.add_argument("before")
    d.add_argument("where")
    w = sub.add_parser("window")
    w.add_argument("where")
    w.add_argument("--since", required=True)
    w.add_argument("--until", required=True)
    w.add_argument("--mine", action="append", default=[], help="substring of your own pen label (repeatable)")
    w.add_argument("--log", help="pytest/check log to read the guard failure from (utf-8 or utf-16)")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    if a.cmd == "snapshot":
        print(json.dumps(snapshot(Path(a.where)), indent=1))
        return 0
    if a.cmd == "diff":
        moved = diff(json.loads(Path(a.before).read_text(encoding="utf-8")), Path(a.where))
        for name, recs in moved.items():
            print(f"MOVED {name}: {len(recs)} new")
            for r in recs:
                print(f"   seq {r.get('seq')} {r.get('kind')} {r.get('time_utc')} {who(r)!r}" if "note" not in r else "   " + r["note"])
        print(f"{len(moved)} chain(s) moved")
        return 3 if moved else 0
    rows = window(Path(a.where), parse_time(a.since), parse_time(a.until), a.mine)
    for r in rows:
        print(f"{r['owner']:7s} {r['chain']} seq {r['seq']} {r['kind']} {r['time_utc']} pid {r['pid']} {r['label']!r}")
    named = guard_chains(read_log(Path(a.log))) if a.log else None
    if named is not None:
        print("guard names:", ", ".join(named) or "(none)")
    text, code = verdict(rows, named)
    print(f"VERDICT: {text}   ({len(rows)} entries in window, {sum(r['owner'] == 'FOREIGN' for r in rows)} foreign)")
    return code


def _selftest() -> bool:
    ok = {}
    root = Path(tempfile.mkdtemp(prefix="chainwin_"))
    shared = root / "shared"
    shared.mkdir()

    def rec(seq, kind, t, label, pid=1):
        return json.dumps({"body": {"label": label, "pid": pid, "via": "cli"}, "hash": f"h{seq}", "kind": kind,
                           "prev": f"h{seq - 1}", "seq": seq, "time_utc": t})

    w = shared / "writer.chain.jsonl"
    w.write_text("\n".join([rec(1, "CLAIM", "2026-10-15T20:00:00+00:00", "max-a1 forge check"),
                            rec(2, "CLAIM", "2026-10-15T21:10:00+00:00", "skills-sync 5"),
                            rec(3, "RELEASE", "2026-10-15T21:12:00+00:00", "skills-sync 5")]) + "\n", encoding="utf-8")
    (shared / "registry.chain.jsonl").write_text(json.dumps(
        {"body": {"project": "tv-core", "run_id": "check-x", "status": "OK"}, "kind": "RUN", "seq": 0,
         "time_utc": "2026-10-15T23:00:00+00:00"}) + "\n{torn", encoding="utf-8")
    t0, t1 = parse_time("2026-10-15T20:57:45Z"), parse_time("2026-10-15T22:51:02Z")
    rows = window(shared, t0, t1, ["max-a1"])
    ok["entries inside the window only (seq 2 and 3, not seq 1 or the 23:00 registry run)"] = [r["seq"] for r in rows] == [2, 3]
    ok["a peer's claim is FOREIGN"] = all(r["owner"] == "FOREIGN" for r in rows)
    ok["my own label is MINE"] = window(shared, parse_time("2026-10-15T19:00Z"), t0, ["max-a1"])[0]["owner"] == "MINE"
    ok["a torn last line is skipped, not fatal"] = len(read_chain(shared / "registry.chain.jsonl")) == 1
    log = "E   AssertionError: a test wrote to the real shared chains: ['D:\\\\work\\\\shared\\\\writer.chain.jsonl']\n"
    ok["guard line parsed to the chain basename"] = guard_chains(log) == ["writer.chain.jsonl"]
    ok["guard + foreign entry on that chain = CONCURRENCY_ARTIFACT (exit 4)"] = verdict(rows, guard_chains(log))[1] == 4
    log2 = log.replace("writer.chain", "registry.chain")
    ok["guard names a chain nobody else touched = REAL_FAULT (exit 5)"] = verdict(rows, guard_chains(log2))[1] == 5
    ok["no log, foreign entries = FOREIGN (exit 3)"] = verdict(rows, None)[1] == 3
    ok["empty window = CLEAN (exit 0)"] = verdict(window(shared, t1, t1, []), None)[1] == 0
    lp = root / "ps.log"
    lp.write_bytes(log.encode("utf-16"))
    ok["a UTF-16 log written by PowerShell is read"] = guard_chains(read_log(lp)) == ["writer.chain.jsonl"]
    before = snapshot(shared)
    with open(w, "a", encoding="utf-8") as fh:
        fh.write(rec(4, "CLAIM", "2026-10-15T22:00:00+00:00", "peer") + "\n")
    moved = diff(before, shared)
    ok["diff names the moved chain and its new entry"] = list(moved) == ["writer.chain.jsonl"] and moved["writer.chain.jsonl"][0]["seq"] == 4
    code = main(["window", str(shared), "--since", "2026-10-15T20:57:45Z", "--until", "2026-10-15T22:51:02Z",
                 "--mine", "max-a1", "--log", str(lp)])
    ok["CLI window+log exits 4"] = code == 4
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main())
