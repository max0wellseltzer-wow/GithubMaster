"""scan_for_live_orders - a safety lint for the paper-only boundary (backs the paper-only skill).

Greps a path for call patterns that place a LIVE order or hit a live trading endpoint, and prints each as
file:line for a human to review. It is a lint, not a blocker: HIGH matches make it exit non-zero so it can gate
CI; MED matches are surfaced for review only. A line acknowledged as simulated/approved with a trailing
`# paper-only-ok` is suppressed.

  HIGH  order-placement verbs (submit_order, place_order, create_order, send_order, live_trading); a method named
        submit / place / send_order - its `def` and its call (`self.broker.submit(order)`); a POST to an /orders
        endpoint (`_req("POST", "/v2/orders", body)`, `requests.post(f"{base}/v2/orders")`). The 2026-10-24 survey
        found tv-exec's real order path, brokers.py:135 `POST /v2/orders`, graded only MED, so a live order path
        passed with exit 0.
  MED   .buy( / .sell(, and GET / DELETE of an /orders endpoint (reads and cancels).
  A thread pool's `executor.submit(` / `pool.submit(` / `ex.submit(` is not an order and is not flagged. A paper URL
  on the line is NOT an acknowledgment: in tv-exec the same POST line serves paper and live by mode.

    python scan_for_live_orders.py <path-to-code>
    python scan_for_live_orders.py --selftest

Pure stdlib. It never executes the code it scans - it reads text only.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ACK = "paper-only-ok"

HIGH = [re.compile(p, re.I) for p in (
    r"\b(submit|place|create|send|new|post)_order\b",      # submit_order / place_order / ...
    r"\.(submit|place|create|send|new)_order\s*\(",        # client.submit_order(
    r"\blive[_-]?trad",                                    # live_trading / live-trade
    r"\bdef\s+(submit|place|send_order)\s*\(",             # a method named submit / place / send_order
    r"\bsend_order\s*\(",
)]
MED = [re.compile(p, re.I) for p in (
    r"\.(buy|sell)\s*\(",                                  # broker.buy( / client.sell(
    r"/v?\d*/?orders\b",                                   # an /orders endpoint (GET / DELETE: review)
)]
ORDERS_EP = re.compile(r"/v?\d*/?orders\b", re.I)
POST = re.compile(r"\bpost\s*\(|[\"']post[\"']|\bmethod\s*=\s*[\"']?post\b", re.I)   # requests.post( / _req("POST" / method="POST"
SUBMIT = re.compile(r"\.(submit|place)\s*\(", re.I)                                  # broker.submit(order)
POOL = re.compile(r"(?:^|[^\w.])(?:\w*(?:executor|pool)\w*|ex|tpe|ppe)\.submit\s*\(", re.I)  # a thread pool, not an order


def grade(line: str):
    """'HIGH' (gates), 'MED' (review) or None for one line of code (the ACK marker is the caller's business)."""
    if any(rx.search(line) for rx in HIGH):
        return "HIGH"
    if SUBMIT.search(line) and not POOL.search(line):
        return "HIGH"                                      # the order path's own call: broker.submit(order)
    if ORDERS_EP.search(line) and POST.search(line):
        return "HIGH"                                      # a POST to an orders endpoint places an order
    if any(rx.search(line) for rx in MED):
        return "MED"
    return None


def scan_text(text: str):
    """Return (high, med): lists of (lineno, line) matches, skipping lines acknowledged with the ACK marker."""
    high, med = [], []
    for i, line in enumerate(text.splitlines(), 1):
        if ACK in line:
            continue
        g = grade(line)
        if g == "HIGH":
            high.append((i, line.strip()))
        elif g == "MED":
            med.append((i, line.strip()))
    return high, med


def scan_path(root: str):
    high, med = [], []
    p = Path(root)
    files = [p] if p.is_file() else [f for f in p.rglob("*.py") if f.is_file()]
    for f in files:
        try:
            h, m = scan_text(f.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        high += [(str(f), n, s) for n, s in h]
        med += [(str(f), n, s) for n, s in m]
    return high, med


def _selftest() -> bool:
    ok = {}
    live = 'resp = api.submit_order(symbol="AAPL", qty=1, side="buy")'
    acked = 'resp = api.submit_order(symbol="AAPL", qty=1)  # paper-only-ok'
    clean = "pnl = engine.simulate(returns); t = nw_tstat(pnl)"
    medline = "broker.buy(100)"
    h, m = scan_text("\n".join([live, acked, clean, medline]))
    hi_lines = {n for n, _ in h}
    md_lines = {n for n, _ in m}
    ok["flags a live submit_order (HIGH)"] = 1 in hi_lines
    ok["ACK marker suppresses the flag"] = 2 not in hi_lines and 2 not in md_lines
    ok["clean simulate line is NOT flagged"] = 3 not in hi_lines and 3 not in md_lines
    ok[".buy( is MED (review), not HIGH"] = (4 in md_lines and 4 not in hi_lines)
    # an all-clean body yields no HIGH -> exit 0 path
    h2, _ = scan_text(clean + "\n" + acked)
    ok["clean+acked body has zero HIGH matches"] = (len(h2) == 0)
    # survey 2026-10-24: tv-exec brokers.py:135 `POST /v2/orders` was MED, so the real order path passed with exit 0
    post = 'r = self._req("POST", "/v2/orders", body)'
    getl = 'r = self._req("GET", f"/v2/orders/{oid}")'
    meth = "def submit(self, order: Order) -> dict:"
    call = "resp = self.broker.submit(order)"
    pool = "fut = ex.submit(fetch, it, root, pacer=pacer)"
    h3, m3 = scan_text("\n".join([post, getl, meth, call, pool]))
    ok["POST /orders, def submit and broker.submit( are HIGH; GET /orders stays MED; a pool's ex.submit( is neither"] = (
        {n for n, _ in h3} == {1, 3, 4} and {n for n, _ in m3} == {2})
    import contextlib
    import io
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "brokers.py"
        f.write_text(post + "\n" + getl + "\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            gated = main([str(f)])
        ok["a file whose only un-acked hit is the POST /orders line gates: exit 1"] = gated == 1
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    high, med = scan_path(argv[0])
    for f, n, s in high:
        print(f"HIGH {f}:{n}: {s}")
    for f, n, s in med:
        print(f"MED  {f}:{n}: {s}")
    if high:
        print(f"\n{len(high)} HIGH order-placement match(es) need a human review "
              f"(add '# {ACK}' to a line that is simulated/approved). {len(med)} MED.")
        return 1
    print(f"no live-order calls found ({len(med)} MED review item(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
