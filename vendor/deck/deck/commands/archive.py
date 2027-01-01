"""deck archive: sessions whose work is over (reborn, retired, handed off, task done, stopped clean) leave the board; auto every 60 s in the live link (config auto_archive); restore puts one back as it was

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "pass"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_archive.py',)


def _archive(a: list, as_json: bool) -> int:
    from deck.handoff import archive
    if a[:1] == ["restore"] and len(a) > 1:
        print(archive.restore(a[1]))
        return 0
    if a[:1] == ["list"]:
        rows = [{"id": k, "label": v.get("label", ""), "task": v.get("task"), **v["archived"]}
                for k, v in core.state()["sessions"].items() if v.get("status") == "archived" and v.get("archived")]
        if as_json:
            _json(rows)
        for r in [] if as_json else rows:
            print(f"{r['id'][:8]} {r['label']:<12} {r['task'] or '-':<5} {r['t']}  {r['why']}  (was {r['was']})")
        if not rows and not as_json:
            print("no archived sessions")
        return 0
    if a and not a[0].startswith("-"):  # one session by hand: the busy guards still hold, the idle rules do not
        s = core.state()
        sid = core._sid(s, a[0])
        f = archive.facts(s, archive._view(), time.time()).get(sid) or {}
        busy = next((w for k, w in (("holder", "holds the slot"), ("waiting", "waits for the slot"),
                                    ("inbox", "an instruction waits for it"), ("in_tool", "a tool of its is running"))
                     if f.get(k)), "")
        if busy:
            print(f"deck archive: {sid[:8]} {busy}; not archived")
            return 3
        why = " ".join(a[1:]) or "archived by the user"
        archive._snap_if_old(sid, f, archive._view())
        print(core.change("session_archive", sid=sid, why=why))
        try:
            live.call("archived", sid, why=why)
        except OSError:
            pass
        return 0
    dry = _bool(a, "--dry")
    rows = archive.sweep(apply=not dry)
    if as_json:
        _json([{"id": k, "archive": go, "why": why} for k, go, why in rows])
        return 0
    for k, go, why in rows:
        print(f"{k[:8]} {'archive' if go else 'keep':<7} {why}")
    print(f"{sum(go for _, go, _ in rows)} of {len(rows)} session(s) {'to archive' if dry else 'archived'}")
    return 0


def run(a: list, as_json: bool) -> int:
    return _archive(a, as_json)
