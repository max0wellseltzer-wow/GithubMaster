#!/usr/bin/env python3
"""Status line (free, no Claude usage): context used, session cost, cache state, and a nudge.
Claude Code pipes session JSON on stdin; this prints one line."""
import json, sys
try: d = json.load(sys.stdin)
except Exception: print("ctx ?"); sys.exit(0)
cw = d.get("context_window") or {}; cost = (d.get("cost") or {}).get("total_cost_usd")
pct = cw.get("used_percentage")
bar = "" if pct is None else "#" * int(pct // 10) + "." * (10 - int(pct // 10))
nudge = "" if pct is None else (" | /clear soon: write checkpoint" if pct >= 60 else " | lean" if pct < 30 else "")
model = (d.get("model") or {}).get("display_name", "")
print(f"{model} ctx [{bar}] {pct if pct is not None else '?'}%"
      + (f" | ${cost:.2f}" if isinstance(cost, (int, float)) else "") + nudge)
