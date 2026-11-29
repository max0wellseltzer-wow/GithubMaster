"""mine2.py: goal 70's check. Top sessions by list spend with what Max first typed and commits via any shell, for classing by hand. usage: python mine2.py <out.txt> [n]"""
import json, pathlib, sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(pathlib.Path(__file__).parent))
PRICE = {"opus-5": (4, 5, 8, .2, 20), "fable": (10, 12.5, 20, .25, 50), "sonnet": (2, 2.5, 4, .1, 10), "haiku": (1, 1.25, 2, .1, 5)}
def usd(model, u):
    p = next((v for k, v in PRICE.items() if k in (model or "")), PRICE["opus-5"])
    c = u.get("cache_creation") or {}
    w1 = c.get("ephemeral_1h_input_tokens", 0); w5 = c.get("ephemeral_5m_input_tokens", u.get("cache_creation_input_tokens", 0) - w1)
    return (u.get("input_tokens", 0) * p[0] + w5 * p[1] + w1 * p[2] + u.get("cache_read_input_tokens", 0) * p[3] + u.get("output_tokens", 0) * p[4]) / 1e6
rows = []
for d in (pathlib.Path.home() / ".claude/projects").iterdir():
    if not d.is_dir() or "Temp" in d.name:
        continue
    for f in d.glob("*.jsonl"):
        typed, seen, tot, commits = [], set(), 0.0, 0
        sub = list((d / f.stem / "subagents").glob("*.jsonl")) if (d / f.stem / "subagents").exists() else []
        for g in [f] + sub:
            for line in g.open(encoding="utf-8", errors="replace"):
                if len(line) > 2_000_000 or ('"type":"assistant"' not in line and '"type":"user"' not in line):
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get("timestamp", "9") < "2026-10-24":
                    continue
                m = e.get("message") or {}; c = m.get("content")
                if e.get("type") == "assistant":
                    if m.get("id") not in seen:
                        seen.add(m.get("id")); tot += usd(m.get("model"), m.get("usage") or {})
                    for b in c if isinstance(c, list) else []:
                        if b.get("type") == "tool_use" and b.get("name") in ("Bash", "PowerShell") and re.search(r"git( -C \S+)? commit|land\.py", str((b.get("input") or {}).get("command"))):
                            commits += 1
                elif g == f and len(typed) < 2:
                    t = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if b.get("type") == "text") if isinstance(c, list) else ""
                    if t.strip() and not t.lstrip().startswith("<"):
                        typed.append(re.sub(r"\s+", " ", t)[:150])
        if tot:
            rows.append((tot, f.stem[:8], commits, typed))
rows.sort(key=lambda r: -r[0])
T = sum(r[0] for r in rows)
with open(sys.argv[1], "w", encoding="utf-8") as w:
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 25
    print(f"total ${T:,.0f}, sessions {len(rows)}, commit commands {sum(r[2] for r in rows)}", file=w)
    run = 0
    for tot, s, c, ty in rows[:n]:
        run += tot
        print(f"${tot:7.0f} cum {run / T:4.0%} {s} commits {c:3} | {' // '.join(ty)[:290]}", file=w)
