"""deck trust: can Deck be trusted right now: doctor, chaos, hook speed, errors, guards, each measured

Its EXAMPLES are its test."""
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import errlog, store
from deck.run import runner

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [(["--quick"], "doctor")]
COVERED_BY = ()


def trust(a, as_json):
    """One screen: is this Deck safe to lean on now? Every line is measured here, now, not remembered."""
    import statistics
    import subprocess
    import sys
    from deck.fix import askfirst, doctor as dr
    from deck.see import insight
    rows = []
    checks = dr.checks(link=False)
    fails = [w for lvl, w, _ in checks if lvl == "FAIL"]
    rows.append(("FAIL" if fails else "ok", f"doctor: {len(checks)} checks, {len(fails)} FAIL" +
                 (f" ({fails[0]})" if fails else "")))
    ch = insight.chaos(quick=_bool(a, "--quick"))
    bad = [r for r in ch if not r[2]]
    rows.append(("FAIL" if bad else "ok", f"chaos: {len(ch) - len(bad)}/{len(ch)} hook runs failed open" +
                 (f" (first: {bad[0][0]} / {bad[0][1]})" if bad else "")))
    entry = os.path.join(runner.PKG, "hookrun.py")
    env = {**os.environ, "DECK_LIVE_URL": "http://127.0.0.1:9", "DECK_NO_AUTOSTART": "1"}
    ms = {}
    for name, args, stdin in (("python start", ["-S", "-c", "pass"], ""),
                              ("status line", ["-S", entry, "statusline"], '{"session_id": "trust"}'),
                              ("pre-tool (read)", ["-S", entry, "pre-tool"],
                               '{"session_id": "trust", "tool_name": "Read", "tool_input": {"file_path": "x"}}')):
        ts = []
        for _ in range(5):
            t0 = _t.perf_counter()
            subprocess.run([sys.executable] + args, input=stdin, text=True,
                           encoding="utf-8", errors="replace", capture_output=True, env=env, timeout=60)
            ts.append((_t.perf_counter() - t0) * 1000)
        ms[name] = statistics.median(ts)
    over = max(ms["status line"], ms["pre-tool (read)"]) - ms["python start"]
    rows.append(("ok" if over < 150 else "warn", f"hot hooks: {over:.0f} ms over a bare Python start of "
                 f"{ms['python start']:.0f} ms (budget 150)"))
    n, by = errlog.summary(86400)
    rows.append(("warn" if n else "ok", f"errors caught in 24 h: {n}" + (f" ({', '.join(sorted(by)[:3])})" if n else "")))
    cfg = store.config()
    guards = [("claim receipts", cfg.get("claim_check", True) is not False),
              ("ask first (secrets, own settings)", askfirst.on()), ("output trim", cfg.get("trim", True) is not False)]
    rows.append(("ok" if all(g for _, g in guards) else "warn",
                 "guards: " + ", ".join(f"{k} {'on' if g else 'OFF'}" for k, g in guards)))
    if as_json:
        _json([{"level": l, "what": w} for l, w in rows])
    else:
        print("\n".join(f"{l:<4} {w}" for l, w in rows))
    return 1 if any(l == "FAIL" for l, _ in rows) else 0


run = trust
