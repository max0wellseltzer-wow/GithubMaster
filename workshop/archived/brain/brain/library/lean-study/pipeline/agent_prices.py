"""agent_prices.py: what one subagent really costs, by type, from transcripts since 10-24 (list estimates). Input for the price-tag hook."""
import json, pathlib, re, statistics, sys, collections
PRICE = {"opus-5": (4, 5, 8, .2, 20), "fable": (10, 12.5, 20, .25, 50), "sonnet": (2, 2.5, 4, .1, 10), "haiku": (1, 1.25, 2, .1, 5)}
def usd(model, u):
    p = next((v for k, v in PRICE.items() if k in (model or "")), PRICE["opus-5"])
    c = u.get("cache_creation") or {}
    w1 = c.get("ephemeral_1h_input_tokens", 0); w5 = c.get("ephemeral_5m_input_tokens", u.get("cache_creation_input_tokens", 0) - w1)
    return (u.get("input_tokens", 0) * p[0] + w5 * p[1] + w1 * p[2] + u.get("cache_read_input_tokens", 0) * p[3] + u.get("output_tokens", 0) * p[4]) / 1e6
by = collections.defaultdict(list); per_sess = collections.Counter()
for d in (pathlib.Path.home() / ".claude/projects").iterdir():
    if not d.is_dir() or "Temp" in d.name:
        continue
    for g in d.glob("*/subagents/*.jsonl"):
        typ = "?"
        meta = g.with_suffix(".meta.json")
        if meta.exists():
            try:
                typ = json.loads(meta.read_text(encoding="utf-8")).get("agentType", "?")
            except ValueError:
                pass
        tot, seen = 0.0, set()
        for line in g.open(encoding="utf-8", errors="replace"):
            if '"type":"assistant"' not in line or len(line) > 2_000_000:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("timestamp", "9") < "2026-10-24":
                continue
            m = e.get("message") or {}
            if m.get("id") not in seen:
                seen.add(m.get("id")); tot += usd(m.get("model"), m.get("usage") or {})
        if tot:
            by[typ].append(tot); per_sess[g.parent.parent.name[:8]] += 1
print("type, n, median, p90, total")
for t, v in sorted(by.items(), key=lambda x: -sum(x[1])):
    v.sort()
    print(f"{t[:22]:22} {len(v):4} ${statistics.median(v):6.2f} ${v[int(.9 * len(v))]:6.2f} ${sum(v):8.0f}")
print("sessions by agents spawned:", per_sess.most_common(8))
print("sessions with 6+:", sum(1 for x in per_sess.values() if x >= 6), "of", len(per_sess))
