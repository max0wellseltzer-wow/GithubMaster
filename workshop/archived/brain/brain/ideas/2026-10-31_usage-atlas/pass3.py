"""Third pass: what cache writes are made of, in dollars at list price (this week, since 10-25, 16 days); cost of scheduled and queued wake-ups;
how top-heavy human turns are; current subagent birth weight by type. Prints short tables."""
import json, re, statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
UTC = timezone.utc
iso = lambda s: datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp()
ROOT = Path.home() / ".claude" / "projects"
P16, P25, PW = iso("2026-10-16T00:00"), iso("2026-10-25T00:00"), iso("2026-10-29T14:00")
PR = {"claude-fable-5-1": 10, "claude-fable-5": 10, "claude-opus-5-5": 4, "claude-opus-5": 5, "claude-sonnet-5-5": 2, "claude-haiku-5-5": .5}
W = lambda r: r["i"] + 1.25 * r["w5"] + 2 * r["w1"] + .1 * r["rd"] + 5 * r["o"]
split = defaultdict(lambda: defaultdict(Counter))
fire, queued, qhead = Counter(), Counter(), Counter()
turns_w, birth, firetitle = [], defaultdict(list), Counter()
seen, seenu = {}, set()
for fx, f in enumerate(sorted(ROOT.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)):
    if f.stat().st_mtime < P16 or "private" in str(f).lower():
        continue
    sub = "subagents" in f.parts
    atype = None
    if sub:
        try:
            atype = json.loads(f.with_name(f.stem + ".meta.json").read_text(encoding="utf-8")).get("agentType")
        except (OSError, ValueError):
            atype = "?"
    R, byid, flag, title, comp_pending, cur_turn = [], {}, None, "", False, None
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            ty = d.get("type")
            if ty == "ai-title":
                title = d.get("aiTitle") or title
                continue
            if ty not in ("assistant", "user", "attachment", "system"):
                continue
            t = d.get("timestamp")
            if not t:
                continue
            try:
                ts = datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            if ts < P16:
                continue
            if ty == "system":
                sb = d.get("subtype")
                if sb == "compact_boundary":
                    comp_pending = True
                elif sb == "scheduled_task_fire":
                    flag = "fire"
                    fire["fires"] += 1
                continue
            if ty == "attachment":
                a = d.get("attachment") or {}
                if a.get("type") == "queued_command":
                    u = d.get("uuid")
                    if u and hash(u) in seenu:
                        continue
                    if u:
                        seenu.add(hash(u))
                    rend = d.get("rendered")
                    tx = rend if isinstance(rend, str) else json.dumps(rend) if rend else str(a.get("prompt") or "")
                    head = re.sub(r"\s+", " ", re.sub(r"<[^>]{1,40}>", "", tx))[:34]
                    qhead[head] += 1
                    flag = flag or "queued"
                continue
            if ty == "user":
                c = (d.get("message") or {}).get("content")
                if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                    continue
                if d.get("isMeta") or d.get("isCompactSummary") or d.get("isVisibleInTranscriptOnly"):
                    continue
                tx = c if isinstance(c, str) else "".join(x.get("text", "") for x in (c or []) if isinstance(x, dict))
                if tx.lstrip().startswith("<task-notification"):
                    flag = "notif"
                elif not (sub and not R):
                    flag = None
                    if cur_turn is not None:
                        turns_w.append(cur_turn)
                    cur_turn = 0.0
                continue
            m = d.get("message") or {}
            u, mid = m.get("usage"), m.get("id")
            if not mid or not isinstance(u, dict) or seen.setdefault(hash(mid), fx) != fx:
                continue
            r = byid.get(mid)
            if r is not None:
                r["o"] = max(r["o"], u.get("output_tokens", 0) or 0)
                continue
            w1 = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0) or 0
            wt = u.get("cache_creation_input_tokens", 0) or 0
            r = {"ts": ts, "i": u.get("input_tokens", 0) or 0, "w5": max(wt - w1, 0), "w1": w1, "rd": u.get("cache_read_input_tokens", 0) or 0, "o": u.get("output_tokens", 0) or 0,
                 "model": m.get("model"), "flag": flag, "comp": comp_pending, "kind": d.get("sessionKind")}
            comp_pending = False
            byid[mid] = r
            R.append(r)
    if cur_turn is not None:
        turns_w.append(cur_turn)
    if not R:
        continue
    stream = "sub" if sub else ("bg" if R[0]["kind"] == "bg" else "main")
    for i, r in enumerate(R):
        c = r["i"] + r["w5"] + r["w1"] + r["rd"]
        wtok = r["w5"] + r["w1"]
        p = PR.get(r["model"], 4)
        usd = (r["w5"] * p * 1.25 + r["w1"] * p * 2) / 1e6
        if i == 0:
            ev = "birth"
            if sub and r["ts"] >= PW:
                birth[str(atype)].append((c, wtok, r["rd"]))
        elif r["comp"]:
            ev = "after compaction"
        else:
            cp = R[i - 1]["i"] + R[i - 1]["w5"] + R[i - 1]["w1"] + R[i - 1]["rd"]
            ev = "cache miss" if cp - r["rd"] >= 1024 else "fresh growth"
        for lab, lo in (("week", PW), ("since 10-25", P25), ("16d", P16)):
            if r["ts"] >= lo:
                s = split[lab][stream + "|" + ev]
                s["tokens"] += wtok
                s["usd"] += usd
                s["n"] += 1
        w = W(r)
        if r["flag"]:
            fire[r["flag"] + ":w"] += w
            fire[r["flag"] + ":replies"] += 1
            if r["flag"] == "fire":
                firetitle[title[:50]] += w
    # turn totals: re-walk is not possible without positions, so sum by human gaps above
    if not sub:
        pass
    # second, simple turn sum by flag None
    tot = 0.0
    for r in R:
        tot += W(r) if r["flag"] is None else 0
    if not sub and tot:
        turns_w.append(-tot)  # session-level marker, ignored below
print("WRITES by event (tokens M, list $, n)")
for lab in ("week", "since 10-25", "16d"):
    g = split[lab]
    tt = sum(v["usd"] for v in g.values())
    print(f" {lab}: total ${tt:.0f}")
    for k, v in sorted(g.items(), key=lambda kv: -kv[1]["usd"])[:9]:
        print(f"   {k:<26} {v['tokens']/1e6:>6.2f}M ${v['usd']:>6.0f} {100*v['usd']/tt:>4.0f}%  n={v['n']:.0f}")
print("\nWAKE COSTS", {k: round(v / 1e6, 2) if k.endswith(":w") else int(v) for k, v in fire.items()})
print("FIRE by session", {k: round(v / 1e6, 2) for k, v in firetitle.most_common(8)})
print("QUEUED heads", qhead.most_common(14))
print("\nSUBAGENT BIRTH this week: type (runs, median context, median write, median read)")
for k, v in sorted(birth.items(), key=lambda kv: -len(kv[1]))[:10]:
    print(f"  {k:<24} {len(v):>4} {st.median(x[0] for x in v):>8.0f} {st.median(x[1] for x in v):>8.0f} {st.median(x[2] for x in v):>8.0f}")
