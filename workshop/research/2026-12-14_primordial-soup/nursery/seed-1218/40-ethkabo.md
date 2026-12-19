<!-- rank 40; operator inversion (L2); generation 1; parents: deck:commands/route.py; roots: deck:commands/route.py; fitness 0.2726 = novelty 0.629 x heredity 0.407 x (0.6 + density 0.464) x (1 + outcross 0.0) -->
# route
"""deck route: which scheduling algorithm the live state picks, why, and its waits
Tests that run it: COVERED_BY."""
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
COVERED_BY = ('tests/test_route.py', 'tests/test_route_controls.py')
def route_admin(sub: str, a: list) -> str:
"""Max's routing controls (also the Deck window's buttons): pin/unpin KIND DIAL [VALUE], switch NAME VALUE,
revive KIND DIAL ROUTER, thumbs TS up|down, label KEY KIND yes|no, import PATH (GithubMaster bench usage.txt)."""
if sub in ("pin", "unpin"):
return f"no dial {dial}; dials: {', '.join(dials.ORDER)}"
for k, m in vs.items() for v, u in m.items() if u > now]
rows = [f"{k} {v}: until {time.strftime('%Y-%m-%d %H:%M', time.localtime(u))}"
vs = s.setdefault("vetoes", {})
return f"{kind} {dial}: pinned to {v} (no learning, no exploring)"
s["pins"][f"{kind}|{dial}"] = v
return f"{dial} takes: {', '.join(map(str, opts))}"
v = next((o for o in opts if str(o) == a[2]), None)
opts = dials.options(dial)
return f"{kind} {dial}: learning again"
s["pins"].pop(f"{kind}|{dial}", None)
return "\n".join(rows) or "no vetoes (deck route veto KIND DIAL VALUE DAYS; KIND * for every kind)"
kind, dial, val = (a[1:4] if off else a[:3]) + [""] * (3 - len(a[1:4] if off else a[:3]))
return f"no dial {dial}; dials: {', '.join(dials.ORDER)}"
if not any(str(o) == val for o in dials.options(dial)):
return f"{dial} takes: {', '.join(map(str, dials.options(dial)))}"
