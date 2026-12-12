"""Second pass, current regime (since --since): shell-as-read streaks, tool pairs, cost per human turn by effort, wake-ups from
background tasks, context growth by effort, what fills context right after a compaction, Write habits, denial texts. Prints short tables."""
import argparse, json, re, statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--since", default="2026-10-25"); A = ap.parse_args()
UTC = timezone.utc
SINCE = datetime.fromisoformat(A.since).replace(tzinfo=UTC).timestamp()
ROOT = Path.home() / ".claude" / "projects"
RO = {"Read", "Grep", "Glob", "ToolSearch", "WebFetch", "WebSearch"}
ROSH = re.compile(r"^\s*(cd\s+\S+\s*(&&|;)\s*)?(sed\s+-n|grep|rg|cat|head|tail|awk|wc|ls|find|git\s+(log|show|diff|status)|get-content|select-string|get-childitem|type)\b", re.I)
W = lambda r: r["i"] + 1.25 * r["w5"] + 2 * r["w1"] + .1 * r["rd"] + 5 * r["o"]
pairs, streak, wake, teff, grow, deny, wr, sm, cyc, rebirth, birth = Counter(), Counter(), Counter(), defaultdict(Counter), defaultdict(list), Counter(), Counter(), defaultdict(Counter), [], Counter(), Counter()
post_c, post_w, post_first, wsz, wrep, nrep = [], [], [], [], Counter(), 0
turnlist = defaultdict(list)
seen, seenu = {}, set()
for fx, f in enumerate(sorted(ROOT.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)):
    if f.stat().st_mtime < SINCE or "private" in str(f).lower():
        continue
    sub = "subagents" in f.parts
    R, byid, turns, pend, comps, items, wpaths = [], {}, [], {}, [], [], Counter()
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            ty = d.get("type")
            if ty not in ("assistant", "user", "attachment", "system"):
                continue
            t = d.get("timestamp")
            if not t:
                continue
            try:
                ts = datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            if ts < SINCE:
                continue
            if ty == "assistant":
                m = d.get("message") or {}
                u, mid = m.get("usage"), m.get("id")
                if not mid or not isinstance(u, dict) or seen.setdefault(hash(mid), fx) != fx:
                    continue
                r = byid.get(mid)
                if r is None:
                    w1 = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0) or 0
                    wt = u.get("cache_creation_input_tokens", 0) or 0
                    r = {"ts": ts, "i": u.get("input_tokens", 0) or 0, "w5": max(wt - w1, 0), "w1": w1, "rd": u.get("cache_read_input_tokens", 0) or 0,
                         "o": 0, "th": 0, "txt": 0, "tools": [], "eff": d.get("perTurnEffort") or d.get("effort"), "model": m.get("model"), "kind": d.get("sessionKind")}
                    byid[mid] = r
                    R.append(r)
                r["o"] = max(r["o"], u.get("output_tokens", 0) or 0)
                r["th"] = max(r["th"], (u.get("output_tokens_details") or {}).get("thinking_tokens", 0) or 0)
                for b in m.get("content") or []:
                    if not isinstance(b, dict):
                        continue
                    if b.get("type") == "text":
                        r["txt"] += len(b.get("text") or "")
                    elif b.get("type") == "tool_use":
                        name, inp = b.get("name") or "?", b.get("input") or {}
                        lab = name
                        if name in ("Bash", "PowerShell"):
                            lab = "shell-read" if ROSH.match(inp.get("command") or "") else "shell-other"
                        r["tools"].append(lab)
                        pend[b.get("id")] = name
                        if name == "Write":
                            n = len(inp.get("content") or "")
                            wsz.append(n)
                            p = str(inp.get("file_path"))
                            wpaths[p] += 1
                            ext = p.rsplit(".", 1)[-1][:6].lower()
                            wr["sub" if sub else "main"] += n
                            wr["ext:" + ext] += n
            elif ty == "user":
                u = d.get("uuid")
                if u:
                    if hash(u) in seenu:
                        continue
                    seenu.add(hash(u))
                m = d.get("message") or {}
                c = m.get("content")
                if d.get("isCompactSummary"):
                    items.append((len(R), "summary", len(json.dumps(c))))
                    continue
                if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                    for b in c:
                        if isinstance(b, dict) and b.get("type") == "tool_result":
                            cc = b.get("content")
                            tx = cc if isinstance(cc, str) else "".join(x.get("text", "") for x in (cc or []) if isinstance(x, dict))
                            items.append((len(R), "tool:" + pend.get(b.get("tool_use_id"), "?"), len(tx)))
                            if b.get("is_error") and (d.get("toolDenialKind") or "hook" in tx[:40].lower()):
                                head = re.sub(r"[A-Za-z]:[\\/]\S+|/\S+/\S+", "<path>", tx[:110])
                                head = re.sub(r"\s+", " ", re.sub(r"\d+", "#", head))
                                deny[pend.get(b.get("tool_use_id"), "?") + " | " + str(d.get("toolDenialKind")) + " | " + head[:90]] += 1
                    continue
                tx = c if isinstance(c, str) else "".join(x.get("text", "") for x in (c or []) if isinstance(x, dict))
                if d.get("isMeta"):
                    items.append((len(R), "meta", len(tx)))
                    continue
                if d.get("isVisibleInTranscriptOnly"):
                    continue
                k = "brief" if sub and not turns else "wake" if tx.lstrip().startswith("<task-notification") else "cmd" if tx.lstrip().startswith(("<command", "<local-command")) else "human"
                turns.append((len(R), k, ts))
                items.append((len(R), "prompt", len(tx)))
            elif ty == "attachment":
                rend = d.get("rendered")
                n = len(rend) if isinstance(rend, str) else (len(json.dumps(rend)) if rend else 0)
                if n:
                    items.append((len(R), "att:" + str((d.get("attachment") or {}).get("type")), n))
            elif ty == "system" and d.get("subtype") == "compact_boundary":
                comps.append(len(R))
    if not R:
        continue
    nrep += len(R)
    Cs = [r["i"] + r["w5"] + r["w1"] + r["rd"] for r in R]
    stream = "sub" if sub else "main"
    for i, r in enumerate(R):
        sm[stream + "|" + str(r["model"])]["w"] += W(r)
        sm[stream + "|" + str(r["model"])]["replies"] += 1
        sm[stream + "|" + str(r["model"])]["out"] += r["o"]
        if i and len(r["tools"]) == 1 and len(R[i - 1]["tools"]) == 1 and r["txt"] < 300 and R[i - 1]["txt"] < 300:
            a, b = R[i - 1]["tools"][0], r["tools"][0]
            pairs[(stream, a, b)] += 1
            ra = a in RO or a == "shell-read"
            rb = b in RO or b == "shell-read"
            if ra and rb:
                streak[stream + ":trips"] += 1
                streak[stream + ":w"] += W(r)
                streak[stream + ":rent_only"] += .1 * r["rd"]
        if i and Cs[i] >= Cs[i - 1] and r["rd"] >= Cs[i - 1] - 1024 and i not in comps:
            grow[str(R[i - 1]["eff"])].append(Cs[i] - Cs[i - 1])
    # turns
    for k, (s, kind, ts) in enumerate(turns):
        e = turns[k + 1][0] if k + 1 < len(turns) else len(R)
        seg = R[s:e]
        w = sum(W(r) for r in seg)
        if kind == "wake":
            wake["n"] += 1
            wake["w"] += w
            wake["replies"] += len(seg)
            if len(seg) <= 1 and not (seg and seg[0]["tools"]):
                wake["empty_n"] += 1
                wake["empty_w"] += w
                if seg:
                    wake["empty_ctx"] += Cs[s]
            if len(seg) <= 2:
                wake["short_n"] += 1
                wake["short_w"] += w
        if kind == "human" and seg and not sub:
            effs = Counter(str(r["eff"]) for r in seg)
            ef = effs.most_common(1)[0][0]
            mdl = str(seg[0]["model"]).replace("claude-", "")
            key = mdl + "|" + ef
            teff[key]["turns"] += 1
            teff[key]["replies"] += len(seg)
            teff[key]["w"] += w
            teff[key]["out"] += sum(r["o"] for r in seg)
            teff[key]["think"] += sum(r["th"] for r in seg)
            teff[key]["ctx"] += sum(Cs[s:e]) / max(len(seg), 1)
            turnlist[key].append(w)
    # compaction cycles
    edges = [0] + comps + [len(R)]
    for a, b in zip(edges, edges[1:]):
        if b <= a:
            continue
        seg = R[a:b]
        if a in comps or a == 0:
            cyc.append({"first": a in comps, "replies": b - a, "w": sum(W(r) for r in seg), "c0": Cs[a], "c1": Cs[b - 1], "w0": W(R[a]), "ww0": R[a]["w1"] + R[a]["w5"], "rd0": R[a]["rd"], "sub": sub})
    for p in comps:
        if p < len(R):
            post_c.append(Cs[p])
            for pos, cat, n in items:
                if pos == p:
                    rebirth[cat] += n
            rebirth["__events"] += 1
    if not sub:
        for pos, cat, n in items:
            if pos == 0:
                birth[cat] += n
        birth["__sessions"] += 1
        post_first.append(Cs[0])
    for p, n in wpaths.items():
        if n > 1:
            wrep["paths_written_2+"] += 1
            wrep["extra_writes"] += n - 1
pct = lambda v, q: sorted(v)[min(int(q * len(v)), len(v) - 1)] if v else 0
print("replies", nrep)
print("\nSTREAM|MODEL", {k: {a: round(b / 1e6, 2) if a != "replies" else int(b) for a, b in v.items()} for k, v in sorted(sm.items(), key=lambda kv: -kv[1]["w"])})
print("\nREAD-ONLY STREAKS incl shell-read", {k: round(v) for k, v in streak.items()})
print("\nTOP SINGLE-TOOL PAIRS", [(f"{a}:{b}>{c}", n) for (a, b, c), n in pairs.most_common(24)])
print("\nWAKES", {k: round(v) for k, v in wake.items()})
print("\nHUMAN TURN by model|effort (turns, replies/turn, w/turn k, median w k, out/turn, think/turn, avg ctx k)")
for k, v in sorted(teff.items(), key=lambda kv: -kv[1]["w"])[:12]:
    print(f"  {k:<22} {v['turns']:>4} {v['replies']/v['turns']:.1f} {v['w']/v['turns']/1e3:.0f}k med={st.median(turnlist[k])/1e3:.0f}k out={v['out']/v['turns']:.0f} think={v['think']/v['turns']:.0f} ctx={v['ctx']/v['turns']/1e3:.0f}k")
print("\nCONTEXT GROWTH per reply by effort (n, median, mean)", {k: (len(v), st.median(v), round(sum(v) / len(v))) for k, v in grow.items() if len(v) > 30})
main_c = [c for c in cyc if c["first"] and not c["sub"] and c["replies"] >= 5]
print("\nCOMPACTION CYCLES main", len(main_c))
if main_c:
    for nm in ("replies", "c0", "c1", "w0", "ww0", "rd0", "w"):
        v = [c[nm] for c in main_c]
        print(f"  {nm}: p25={pct(v,.25):.0f} median={st.median(v):.0f} p75={pct(v,.75):.0f}")
    print("  weighted per reply", round(sum(c["w"] for c in main_c) / sum(c["replies"] for c in main_c)))
ev = rebirth.pop("__events", 1)
print("\nREBIRTH after compaction, chars each at first reply, events", ev, "median C", post_c and st.median(post_c))
print(" ", {k: round(v / ev) for k, v in rebirth.most_common(18)}, "total/each", round(sum(rebirth.values()) / ev))
ss = birth.pop("__sessions", 1)
print("\nBIRTH of main sessions, chars each before first reply, sessions", ss, "median C", post_first and st.median(post_first), "p25", pct(post_first, .25), "p75", pct(post_first, .75))
print(" ", {k: round(v / ss) for k, v in birth.most_common(18)}, "total/each", round(sum(birth.values()) / ss))
print("\nWRITE tool: calls", len(wsz), "chars p50", pct(wsz, .5), "p90", pct(wsz, .9), "p99", pct(wsz, .99), "max", max(wsz or [0]), "sum M", round(sum(wsz) / 1e6, 2))
print(" ", {k: round(v / 1e6, 2) for k, v in wr.most_common(10)}, dict(wrep))
print("\nDENIALS AND HOOK BLOCKS")
for k, n in deny.most_common(16):
    print(f"  {n:>4} {k}")
