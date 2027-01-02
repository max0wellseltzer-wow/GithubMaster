"""deck cpu: each session's context against what its task needs (rebirth, swap, heavy, run); place WORDS: which session takes a job; replay DIR: the rules on real transcripts; tune DIR: the rebirth_at dial on them"""
from deck.commands._kit import _flag, _json, live, p

USAGE = ("deck cpu [place WORDS [--paths A,B] [--go [--cloud]] | auto [on|off|fresh] | replay [DIR] [--limit N] | "
         "tune [DIR] [--limit N]]")
JOB = "sessions"
TOOL = None
EXAMPLES = [(["replay", "/nonexistent-deck-dir"], "0 sessions")]
COVERED_BY = ("tests/test_cpu.py",)


def run(a: list, as_json: bool) -> int:
    import os
    from deck.sessions import cpu
    if a and a[0] == "auto":  # new tasks placed by themselves: on (tell the session holding the files), fresh (also
        from deck.base import store  # start a session when none does), off
        cfg = store.config()
        if len(a) > 1:
            if a[1] not in ("on", "off", "fresh"):
                p("deck cpu auto on|off|fresh")
                return 2
            cfg["auto_place"] = {"on": True, "off": False, "fresh": "fresh"}[a[1]]
            store.save_config(cfg)
        v = cfg.get("auto_place")
        p("auto place: " + ("fresh (a new task goes to the session holding its files, else a new session on the "
                            "routed model)" if v == "fresh" else "on (a new task goes to the session holding its "
                            "files; none: it waits)" if v else "off (deck cpu place WORDS --go places one by hand)"))
        return 0
    if a and a[0] in ("replay", "tune"):
        rest = [x for x in a[1:] if not x.startswith("--")]
        lim = _flag(a, "--limit", "")
        folder = rest[0] if rest and rest[0] != lim else os.path.expanduser("~/.claude/projects")
        ats = (0.8, 1.15, 1.5, 2.0, 3.0) if a[0] == "tune" else (1.15,)
        got = cpu.replay(folder, int(lim or 200), ats)
        if as_json:
            _json(got)
            return 0
        p(f"{got['sessions']} sessions replayed from {folder}")
        if got["sessions"]:
            p(f"  as they ran: {got['stay']:,} input-token equivalents")
            p("  rule   rebirth_at  saves (as assumed)  saves (honest: real re-reads)  rebirths")
            for r in got["rows"]:
                if a[0] == "replay" or r["rule"] == "fixed":
                    def pct(x):
                        return f"{100 * (got['stay'] - x) / max(got['stay'], 1):.0f}%"
                    p(f"  {r['rule']:6} {r['at']:>10}  {pct(r['cost']):>18}  {pct(r['honest']):>29}  {r['births']:>8}")
        return 0
    try:
        ram = live.call("state", wait_ms=3000).get("state", {})
    except OSError:
        ram = None
    if a and a[0] == "place":
        go, cloud = "--go" in a, "--cloud" in a
        a = [x for x in a if x not in ("--go", "--cloud")]
        paths = [x for x in _flag(a, "--paths", "").split(",") if x]
        words = " ".join(x for x in a[1:] if not x.startswith("--") and x != _flag(a, "--paths", ""))
        got = cpu.place(cpu.sessions_now(ram), paths, words)
        if go:
            got["did"] = cpu.dispatch(got, words, os.getcwd(), cloud)
        _json(got) if as_json else p((got["sid"][:8] + ": " if got["sid"] else "fresh: ") + got["why"]
                                     + ("\n  " + ", ".join(got.get("files", [])) if got.get("files") else "")
                                     + ("\n" + got["did"] if go else ""))
        return 0
    if ram is None:
        p("The live link is not running (start it: deck live). `deck cpu place` works without it.")
        return 2
    rows = cpu.table(ram)
    if as_json:
        _json(rows)
        return 0
    if not rows:
        p("no sessions on the live link")
    for r in rows:
        p(f"{r['sid'][:8]} {r['state']:7} ctx {r['ctx'] // 1000:>4}k  need {r['need'] // 1000:>3}k  x{r['fit']:<4} "
          f"{r['verdict']:7} {r['why']}")
    return 0
