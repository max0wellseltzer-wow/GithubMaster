"""Deep token audit of Claude Code transcripts. Reads ~/.claude/projects (streaming), writes one JSON of aggregates.
    python deep_audit.py --since 2026-10-16 --until 2026-10-31 --out deep_16d.json
Weights as tools/usage_meter.py: input 1, 5m write 1.25, 1h write 2, read 0.1, output 5. Rent figures are in chars x weight;
divide by chars-per-token when rendering. Keeps metadata, tool names, paths, 60-char prompt heads; no message bodies."""
import argparse, bisect, json, re, statistics as st, zlib
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--since"); ap.add_argument("--until"); ap.add_argument("--out")
A = ap.parse_args()
UTC = timezone.utc
SINCE = datetime.fromisoformat(A.since).replace(tzinfo=UTC).timestamp()
UNTIL = (datetime.fromisoformat(A.until).replace(tzinfo=UTC) + timedelta(days=1)).timestamp()
ROOT = Path.home() / ".claude" / "projects"
NY = timezone(timedelta(hours=-4))
RO = {"Read", "Grep", "Glob", "ToolSearch", "WebFetch", "WebSearch", "LS", "NotebookRead"}
BANDS = [25, 50, 75, 100, 125, 150, 200, 400, 1000]
GAPS = [(60, "<1m"), (300, "1-5m"), (900, "5-15m"), (3600, "15-60m"), (7200, "1-2h"), (28800, "2-8h"), (1e12, "8h+")]
PBINS = [(5, "1-5"), (20, "6-20"), (100, "21-100"), (500, "101-500"), (2000, "501-2k"), (10000, "2k-10k"), (1e12, "10k+")]
AGEB = [10, 25, 50, 100, 200, 500, 1000, 10**9]
ctr = lambda: defaultdict(float)
G = defaultdict(lambda: defaultdict(ctr))
T = Counter()
sizes = defaultdict(list)
calib, thinkcal, sessions, quota, briefs = [], [], [], [], []
hour_cost, hour_sess = Counter(), defaultdict(set)
first_c = defaultdict(list)
comp_rows = []
seen_ids, seen_uu = {}, set()


def W(r):
    return r["i"] + 1.25 * r["w5"] + 2 * r["w1"] + .1 * r["rd"] + 5 * r["o"]


def band(c):
    k = c / 1000
    for b in BANDS:
        if k < b:
            return f"<{b}k"
    return "1M+"


def label(v, table):
    for lim, name in table:
        if v < lim:
            return name
    return table[-1][1]


def ts_of(d):
    t = d.get("timestamp")
    if not t:
        return None
    try:
        return datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def text_of(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in c)
    return ""


def bash_key(cmd):
    s = re.sub(r"^\s*cd\s+\S+\s*(&&|;)\s*", "", cmd or "")
    w = s.split()
    if not w:
        return "(empty)"
    h = w[0].lower().strip('"\'')
    if h in ("python", "python3", "py", "node", "bash", "sh", "uv", "npx", "powershell", "pwsh", "&"):
        a = next((x for x in w[1:] if not x.startswith("-")), "")
        return h + " " + re.split(r"[\\/]", a.strip('"\''))[-1][:40]
    if h in ("git", "gh", "claude", "npm", "pip"):
        return h + " " + (w[1] if len(w) > 1 else "")
    if h.startswith("$"):
        return "(ps variable script)"
    return h[:30]


def path_key(p):
    p = (p or "").replace("\\", "/")
    low = p.lower()
    if "/private/" in low:
        return "(private)"
    if "/temp/" in low or "/tmp/" in low:
        return "(temp)/" + p.rsplit("/", 1)[-1]
    p = re.sub(r"(?i)^c:/users/max/", "~/", p)
    p = re.sub(r"(?i)^c:/autotrade/", "", p)
    return p


def add_prompt(turns, n, ts, text, d, sub):
    t = text.lstrip()
    if sub and not turns:
        kind = "subagent-brief"
    elif t.startswith("<task-notification"):
        kind = "task-notification"
    elif t.startswith("<command") or t.startswith("<local-command"):
        kind = "slash-command"
    elif d.get("scheduledFireId") or d.get("scheduledTaskId"):
        kind = "scheduled"
    else:
        kind = "human"
    turns.append({"s": n, "ts": ts, "len": len(text), "head": re.sub(r"\s+", " ", t)[:60], "kind": kind,
                  "src": str(d.get("promptSource")), "orig": str(d.get("turnOrigin") or d.get("origin"))[:30]})


def process(path, fx):
    sub = "subagents" in path.parts
    agent_type = None
    if sub:
        m = path.with_name(path.stem + ".meta.json")
        try:
            agent_type = json.loads(m.read_text(encoding="utf-8")).get("agentType")
        except (OSError, ValueError):
            agent_type = "(no meta)"
    R, items, turns, comps, pend = [], [], [], [], {}
    byid, title, skillids, atts_now = {}, None, {}, set()
    dup_crc, seg = {}, 0
    with path.open(encoding="utf-8", errors="replace") as fh:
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
            ts = ts_of(d)
            if ts is None or not SINCE <= ts < UNTIL:
                continue
            if ty == "assistant":
                m = d.get("message") or {}
                mid = m.get("id")
                u = m.get("usage")
                if d.get("isApiErrorMessage") or d.get("apiError"):
                    T["api_error_rows"] += 1
                    G["api_err"][str(d.get("apiErrorStatus"))]["n"] += 1
                if not mid or not isinstance(u, dict):
                    continue
                h = hash(mid)
                if seen_ids.setdefault(h, fx) != fx:
                    continue
                r = byid.get(mid)
                if r is None:
                    cc = u.get("cache_creation") or {}
                    w1 = cc.get("ephemeral_1h_input_tokens", 0) or 0
                    wt = u.get("cache_creation_input_tokens", 0) or 0
                    r = {"ts": ts, "i": u.get("input_tokens", 0) or 0, "w5": max(wt - w1, 0), "w1": w1,
                         "rd": u.get("cache_read_input_tokens", 0) or 0, "o": u.get("output_tokens", 0) or 0,
                         "o0": u.get("output_tokens", 0) or 0, "th": 0, "txt": 0, "tools": [],
                         "model": m.get("model"), "eff": d.get("perTurnEffort") or d.get("effort"),
                         "skill": d.get("attributionSkill"), "ver": d.get("version"),
                         "kind": d.get("sessionKind"), "entry": d.get("entrypoint"), "atts": atts_now}
                    atts_now = set()
                    byid[mid] = r
                    R.append(r)
                    if d.get("isSidechain") and not sub:
                        T["inline_sidechain_replies"] += 1
                r["o"] = max(r["o"], u.get("output_tokens", 0) or 0)
                r["th"] = max(r["th"], (u.get("output_tokens_details") or {}).get("thinking_tokens", 0) or 0)
                r["iter"] = u.get("iterations") or r.get("iter")
                st_ = u.get("server_tool_use") or {}
                r["ws"] = max(r.get("ws", 0), st_.get("web_search_requests", 0) or 0)
                r["wf"] = max(r.get("wf", 0), st_.get("web_fetch_requests", 0) or 0)
                r["tier"], r["speed"] = u.get("service_tier"), u.get("speed")
                if d.get("quotaLimits") and (not quota or quota[-1][1] != d["quotaLimits"]) and len(quota) < 6000:
                    quota.append((ts, d["quotaLimits"]))
                ci = len(R) - 1
                for b in (m.get("content") or []):
                    if not isinstance(b, dict):
                        continue
                    bt = b.get("type")
                    if bt == "text":
                        n = len(b.get("text") or "")
                        r["txt"] += n
                        items.append((ci, "assistant", "text", n))
                    elif bt == "tool_use":
                        name = b.get("name") or "?"
                        inp = b.get("input") or {}
                        r["tools"].append(name)
                        n = len(json.dumps(inp))
                        items.append((ci, "assistant", "input:" + name, n))
                        G["tool"][name]["calls"] += 1
                        G["tool"][name]["input_chars"] += n
                        key = name
                        if name in ("Read", "Edit", "Write", "NotebookEdit"):
                            key = path_key(inp.get("file_path"))
                        elif name in ("Bash", "PowerShell"):
                            key = bash_key(inp.get("command"))
                        elif name == "Skill":
                            key = str(inp.get("skill"))
                            skillids[b.get("id")] = key
                        elif name in ("Agent", "Task"):
                            key = str(inp.get("subagent_type"))
                            G["agent_calls"][f'{key}|{inp.get("model")}']["n"] += 1
                            G["agent_calls"][f'{key}|{inp.get("model")}']["brief_chars"] += len(inp.get("prompt") or "")
                        elif name in ("Grep", "Glob"):
                            key = name + " " + str(inp.get("output_mode") or "")
                        pend[b.get("id")] = (name, key)
            elif ty == "user":
                u = d.get("uuid")
                if u:
                    h = hash(u)
                    if h in seen_uu:
                        continue
                    seen_uu.add(h)
                m = d.get("message") or {}
                c = m.get("content")
                if d.get("toolDenialKind"):
                    G["denials"][str(d.get("toolDenialKind"))]["n"] += 1
                a = len(R) - 1
                if d.get("isCompactSummary"):
                    items.append((a, "compact-summary", "summary", len(text_of(c))))
                    continue
                if isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                    for b in c:
                        if not isinstance(b, dict) or b.get("type") != "tool_result":
                            continue
                        name, key = pend.get(b.get("tool_use_id"), ("?", "?"))
                        tx = text_of(b.get("content"))
                        n = len(tx)
                        items.append((a, "tool:" + name, key, n))
                        if len(sizes[name]) < 40000:
                            sizes[name].append(n)
                        G["tool"][name]["result_chars"] += n
                        if b.get("is_error"):
                            G["tool"][name]["errors"] += 1
                            norm = re.sub(r"[A-Za-z]:[\\/]\S+|/\S+/\S+", "<path>", tx[:90])
                            norm = re.sub(r"[0-9a-fA-F]{6,}|\d+", "#", norm)
                            G["errtext"][name + " | " + re.sub(r"\s+", " ", norm)[:70]]["n"] += 1
                            if R:
                                R[-1]["err"] = R[-1].get("err", 0) + 1
                        if n >= 500:
                            k = zlib.crc32(tx.encode("utf-8", "replace"))
                            if k in dup_crc:
                                lab = "same_segment" if dup_crc[k] == seg else "after_compaction"
                                G["dups"][lab]["n"] += 1
                                G["dups"][lab]["chars"] += n
                                G["duptool"][name]["n"] += 1
                                G["duptool"][name]["chars"] += n
                            dup_crc[k] = seg
                    continue
                tx = text_of(c)
                if d.get("isMeta"):
                    sid = d.get("sourceToolUseID")
                    if sid in skillids:
                        items.append((a, "skill-body", skillids[sid], len(tx)))
                    else:
                        items.append((a, "meta", re.sub(r"\s+", " ", tx)[:28], len(tx)))
                    continue
                if d.get("isVisibleInTranscriptOnly"):
                    continue
                add_prompt(turns, len(R), ts, tx, d, sub)
                items.append((a, "prompt", "prompt", len(tx)))
            elif ty == "attachment":
                u = d.get("uuid")
                if u:
                    h = hash(u)
                    if h in seen_uu:
                        continue
                    seen_uu.add(h)
                at = d.get("attachment") or {}
                k = at.get("type") or "?"
                rend = d.get("rendered")
                n = len(rend) if isinstance(rend, str) else (len(json.dumps(rend)) if rend else 0)
                raw = len(line)
                G["att"][k]["n"] += 1
                G["att"][k]["rendered_chars"] += n
                G["att"][k]["raw_bytes"] += raw
                atts_now.add(k)
                if n:
                    items.append((len(R) - 1, "att:" + k, k, n))
                if k in ("hook_success", "hook_system_message", "hook_additional_context", "hook_blocking_error"):
                    hk = f'{at.get("hookEvent")}|{at.get("hookName")}'
                    cmd = str(at.get("command") or "")
                    if cmd:
                        hk += "|" + re.split(r"[\\/ ]", cmd.strip('"'))[-1][:30]
                    G["hooks"][hk]["n"] += 1
                    G["hooks"][hk]["chars"] += n
                    items.append((len(R) - 1, "hooktag", hk, 0))
                if not R and not sub:
                    G["birth_att"][k]["n"] += 1
                    G["birth_att"][k]["chars"] += n
            elif ty == "system":
                sb = d.get("subtype")
                G["system"][str(sb)]["n"] += 1
                if sb in ("compact_boundary", "microcompact_boundary"):
                    cm = d.get("compactMetadata") or d.get("microcompactMetadata") or {}
                    comps.append(len(R))
                    seg += 1
                    atts_now.add("__compact__")
                    if len(comp_rows) < 5000:
                        comp_rows.append({"sb": sb, "trigger": cm.get("trigger"), "pre": cm.get("preTokens"),
                                          "post": cm.get("postTokens"), "ms": cm.get("durationMs"), "ts": ts})
    if not R:
        return
    N = len(R)
    Cs = [r["i"] + r["w5"] + r["w1"] + r["rd"] for r in R]
    wsum = sum(r["w5"] * 1.25 + r["w1"] * 2 for r in R)
    wtot = sum(r["w5"] + r["w1"] for r in R)
    wr = wsum / wtot if wtot else 2.0
    stream = "sub" if sub else ("bg" if R[0]["kind"] == "bg" else "main")
    ses_w = 0.0
    seg_starts = [0] + comps
    for ix, r in enumerate(R):
        w = W(r)
        ses_w += w
        day = datetime.fromtimestamp(r["ts"], UTC).strftime("%Y-%m-%d")
        c = Cs[ix]
        T["replies"] += 1
        for k, v in (("input", r["i"]), ("w5", r["w5"]), ("w1h", r["w1"]), ("read", r["rd"]), ("output", r["o"]),
                     ("o_first", r["o0"]), ("thinking", r["th"]), ("weighted", w)):
            T[k] += v
            G["stream"][stream][k] += v
            G["day"][day][k] += v
            G["model"][str(r["model"])][k] += v
        G["stream"][stream]["replies"] += 1
        G["day"][day]["replies"] += 1
        G["model"][str(r["model"])]["replies"] += 1
        G["day_stream"][day][stream] += w
        G["day_model"][day][str(r["model"])] += w
        ek = f'{r["model"]}|{r["eff"]}'
        for k, v in (("replies", 1), ("output", r["o"]), ("thinking", r["th"]), ("weighted", w), ("ctx", c),
                     ("text_chars", r["txt"]), ("tools", len(r["tools"]))):
            G["effort"][ek][k] += v
        G["day_eff"][day][str(r["eff"])] += r["o"]
        b = band(c)
        G["band"][b]["replies"] += 1
        G["band"][b]["weighted"] += w
        G["band"][b]["read_w"] += .1 * r["rd"]
        age = next(a for a in AGEB if ix < a)
        G["age"][str(age)]["replies"] += 1
        G["age"][str(age)]["weighted"] += w
        G["age"][str(age)]["ctx"] += c
        G["ver"][str(r["ver"])]["replies"] += 1
        G["ver"][str(r["ver"])]["weighted"] += w
        G["skill"][str(r["skill"])]["replies"] += 1
        G["skill"][str(r["skill"])]["weighted"] += w
        G["entry"][f'{r["entry"]}|{r["kind"]}']["replies"] += 1
        G["entry"][f'{r["entry"]}|{r["kind"]}']["weighted"] += w
        G["ntools"][str(min(len(r["tools"]), 6))]["replies"] += 1
        G["ntools"][str(min(len(r["tools"]), 6))]["weighted"] += w
        for it in (r.get("iter") or []):
            if isinstance(it, dict):
                ity = str(it.get("type"))
                G["iter"][ity]["n"] += 1
                G["iter"][ity]["in"] += it.get("input_tokens", 0) or 0
                G["iter"][ity]["out"] += it.get("output_tokens", 0) or 0
                G["iter"][ity]["read"] += it.get("cache_read_input_tokens", 0) or 0
                G["iter"][ity]["write"] += it.get("cache_creation_input_tokens", 0) or 0
                G["iter"][ity]["model:" + str(it.get("model"))] += 1
        T["web_search"] += r.get("ws", 0)
        T["web_fetch"] += r.get("wf", 0)
        G["tier"][f'{r.get("tier")}|{r.get("speed")}']["n"] += 1
        hk = datetime.fromtimestamp(r["ts"], NY)
        G["hod"][f"{hk.hour:02d}"]["weighted"] += w
        G["hod"][f"{hk.hour:02d}"]["replies"] += 1
        G["dow"][hk.strftime("%a")]["weighted"] += w
        hb = int(r["ts"] // 3600)
        hour_cost[hb] += w
        hour_sess[hb].add(fx)
        # narration tax
        if r["tools"]:
            G["text"]["narration"]["chars"] += r["txt"]
            G["text"]["narration"]["replies"] += 1
        else:
            G["text"]["final"]["chars"] += r["txt"]
            G["text"]["final"]["replies"] += 1
        # cache behaviour against the previous reply
        if ix:
            p, cp = R[ix - 1], Cs[ix - 1]
            gap = r["ts"] - p["ts"]
            gl = label(gap, GAPS)
            G["gap"][gl]["replies"] += 1
            G["gap"][gl]["ctx"] += c
            rew = max(0, cp - r["rd"])
            for a in r["atts"]:
                G["att_lift"][a]["all"] += 1
            if rew >= 1024:
                compact = "__compact__" in r["atts"]
                if compact:
                    why = "compaction"
                elif gap >= 3600:
                    why = "idle>1h (TTL)"
                elif gap >= 300 and p["w1"] == 0 and p["w5"] > 0:
                    why = "idle>5m (5m TTL)"
                elif r["model"] != p["model"]:
                    why = "model switch"
                elif r["eff"] != p["eff"]:
                    why = "effort change"
                elif r["ver"] != p["ver"]:
                    why = "version change"
                else:
                    why = "UNEXPLAINED"
                cost = rew * (wr - .1)
                G["miss"][why]["n"] += 1
                G["miss"][why]["rewrite_tokens"] += rew
                G["miss"][why]["extra_weighted"] += cost
                G["miss_stream"][stream + "|" + why]["extra_weighted"] += cost
                G["gap"][gl]["misses"] += 1
                G["gap"][gl]["extra_weighted"] += cost
                if rew >= .5 * cp:
                    G["miss"][why]["big"] += 1
                if why == "UNEXPLAINED":
                    for a in r["atts"]:
                        G["att_lift"][a]["unexpl"] += 1
                    G["unexpl_gapband"][gl]["n"] += 1
                    G["unexpl_gapband"][gl]["w"] += cost
                if why == "idle>1h (TTL)":
                    # /clear plus a 25k restart instead of re-warming
                    k = next((q for q in comps if q > ix), N)
                    left = k - ix
                    G["sim"]["ttl_return"]["n"] += 1
                    G["sim"]["ttl_return"]["ctx"] += c
                    G["sim"]["ttl_return"]["rewarm_w"] += rew * wr
                    if c > 25000:
                        G["sim"]["ttl_return"]["saved_if_clear_25k"] += (c - 25000) * wr + .1 * (c - 25000) * left - 7500
            if "__compact__" in r["atts"]:
                G["sim"]["first_after_compact"]["n"] += 1
                G["sim"]["first_after_compact"]["w"] += w
        # streaks
        if ix and len(r["tools"]) == 1 and r["tools"][0] in RO and r["txt"] < 300 and len(R[ix - 1]["tools"]) == 1 \
                and R[ix - 1]["tools"][0] in RO and R[ix - 1]["txt"] < 300:
            T["ro_streak_extra_trips"] += 1
            T["ro_streak_w"] += w
            T["ro_streak_read_w"] += .1 * r["rd"]
        if ix and len(r["tools"]) == 1 and len(R[ix - 1]["tools"]) == 1 and r["txt"] < 300 and R[ix - 1]["txt"] < 300:
            T["single_streak_extra_trips"] += 1
            T["single_streak_w"] += w
        if ix and R[ix - 1].get("err"):
            T["after_error_replies"] += 1
            T["after_error_w"] += w
    # calibration: one tool result between two replies
    byafter = defaultdict(list)
    for it in items:
        if it[1].startswith("tool:") or it[1].startswith("att:") or it[1] in ("prompt", "meta", "skill-body", "compact-summary"):
            byafter[it[0]].append(it)
    for ix in range(N - 1):
        lst = byafter.get(ix, [])
        if len(lst) == 1 and lst[0][1].startswith("tool:") and "__compact__" not in R[ix + 1]["atts"] and R[ix + 1]["rd"] >= Cs[ix] - 1024:
            dc = Cs[ix + 1] - Cs[ix]
            o, th = R[ix]["o"], R[ix]["th"]
            if lst[0][3] >= 2000 and len(calib) < 60000:
                calib.append((lst[0][1][5:], lst[0][3], dc, o, th))
            if lst[0][3] < 300 and th > 300 and len(thinkcal) < 60000:
                thinkcal.append((dc, o, th, lst[0][3]))
    # rent
    for a, cat, key, chars in items:
        if cat == "hooktag" or not chars:
            continue
        j = bisect.bisect_right(comps, a + 1)
        end = comps[j] if j < len(comps) else N
        n = max(0, end - (a + 1))
        rent = chars * (wr + .1 * n)
        g = cat if not cat.startswith("tool:") else "tool"
        G["rent_cat"][cat]["chars"] += chars
        G["rent_cat"][cat]["rent"] += rent
        G["rent_cat"][cat]["n"] += 1
        G["rent_cat"][cat]["replies_held"] += n
        if cat == "tool:Read":
            G["rent_read"][key]["n"] += 1; G["rent_read"][key]["chars"] += chars; G["rent_read"][key]["rent"] += rent
        elif cat in ("tool:Bash", "tool:PowerShell"):
            G["rent_shell"][key]["n"] += 1; G["rent_shell"][key]["chars"] += chars; G["rent_shell"][key]["rent"] += rent
        elif cat == "skill-body":
            G["rent_skill"][key]["n"] += 1; G["rent_skill"][key]["chars"] += chars; G["rent_skill"][key]["rent"] += rent
        elif cat == "assistant":
            G["rent_asst"][key]["n"] += 1; G["rent_asst"][key]["chars"] += chars; G["rent_asst"][key]["rent"] += rent
        elif cat == "meta":
            G["rent_meta"][key]["n"] += 1; G["rent_meta"][key]["chars"] += chars; G["rent_meta"][key]["rent"] += rent
        if g == "tool":
            for capk in (1, 2, 5, 10, 20):
                cap = capk * 1000 * 3.6
                if chars > cap:
                    G["sim_cap"][f"{capk}k"]["saved_rent"] += (chars - cap) * (wr + .1 * n)
                    G["sim_cap"][f"{capk}k"]["hits"] += 1
            for keep in (3, 5, 10, 20, 50):
                G["sim_age"][str(keep)]["saved_rent"] += chars * .1 * max(0, n - keep)
    # session split simulation (main streams only)
    if not sub:
        cuts = comps + [N]
        s0 = 0
        for e in cuts:
            for M in (25, 50, 100, 200, 300):
                k = M
                saved = 0.0
                while s0 + k < e:
                    cc = Cs[s0 + k]
                    if cc > 25000:
                        hi = min(s0 + k + M, e)
                        saved += .1 * (cc - 25000) * (hi - (s0 + k)) - (25000 * wr + 7500)
                    k += M
                G["sim_split"][str(M)]["net"] += saved
            s0 = e
    # turns
    for k, t in enumerate(turns):
        e = turns[k + 1]["s"] if k + 1 < len(turns) else N
        w = sum(W(r) for r in R[t["s"]:e])
        n = e - t["s"]
        tk = t["kind"]
        G["turn"][tk]["n"] += 1
        G["turn"][tk]["w"] += w
        G["turn"][tk]["replies"] += n
        if tk == "human":
            pb = label(t["len"], PBINS)
            G["pbin"][pb]["n"] += 1
            G["pbin"][pb]["w"] += w
            G["pbin"][pb]["replies"] += n
            hd = t["head"].lower()[:40]
            G["prompts"][hd]["n"] += 1
            G["prompts"][hd]["w"] += w
            G["promptsrc"][t["src"] + "|" + t["orig"]]["n"] += 1
            G["promptsrc"][t["src"] + "|" + t["orig"]]["w"] += w
            sizes["__turn_w"].append(w)
            sizes["__turn_replies"].append(n)
    # unattended burn
    hts = [t["ts"] for t in turns if t["kind"] == "human"]
    for r in R:
        j = bisect.bisect_right(hts, r["ts"]) - 1
        lag = r["ts"] - hts[j] if j >= 0 else 1e9
        lab = "<5m" if lag < 300 else "5-30m" if lag < 1800 else "30m-2h" if lag < 7200 else "2h+" if lag < 1e8 else "no human prompt"
        G["since_human"][stream + "|" + lab]["w"] += W(r)
        G["since_human"][stream + "|" + lab]["replies"] += 1
    if not sub:
        first_c[(datetime.fromtimestamp(R[0]["ts"], UTC).strftime("%Y-%m-%d"), str(R[0]["kind"]))].append(Cs[0])
    parent = path.parent.parent.name if sub else path.stem
    sessions.append({"id": path.stem[:8], "parent": parent[:8], "sub": sub, "type": agent_type, "title": (title or "")[:70], "start": R[0]["ts"],
                     "end": R[-1]["ts"], "replies": N, "w": ses_w, "maxc": max(Cs), "firstc": Cs[0], "comps": len(comps), "stream": stream,
                     "human": sum(1 for t in turns if t["kind"] == "human"), "model": str(R[0]["model"]), "output": sum(r["o"] for r in R),
                     "reply_w": sum(r["i"] + r["w5"] + r["w1"] + r["rd"] for r in R), "project": path.parts[len(ROOT.parts)][:40]})
    if sub:
        at = str(agent_type)
        G["agent_type"][at]["runs"] += 1
        G["agent_type"][at]["replies"] += N
        G["agent_type"][at]["w"] += ses_w
        G["agent_type"][at]["model:" + str(R[0]["model"])] += 1
        G["agent_type"][at]["first_c"] += Cs[0]


files = sorted(ROOT.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)
for fx, f in enumerate(files):
    try:
        if f.stat().st_mtime < SINCE:
            continue
        if "private" in str(f).lower():
            continue
        process(f, fx)
    except OSError:
        continue


def pct(v, q):
    if not v:
        return 0
    v = sorted(v)
    return v[min(int(q * len(v)), len(v) - 1)]


out = {"T": dict(T), "G": {k: {a: dict(b) for a, b in v.items()} for k, v in G.items()}}
out["sizes"] = {k: {"n": len(v), "p50": pct(v, .5), "p90": pct(v, .9), "p99": pct(v, .99), "max": max(v) if v else 0, "sum": sum(v)} for k, v in sizes.items()}
cal = defaultdict(list)
for name, ch, dc, o, th in calib:
    t = dc - (o - th)
    if t > 200:
        cal[name].append(ch / t)
out["cpt"] = {k: {"n": len(v), "median_chars_per_token": round(st.median(v), 2)} for k, v in cal.items() if len(v) >= 20}
if thinkcal:
    out["think_retained"] = {"n": len(thinkcal), "median_dc_minus_out": st.median(x[0] - x[1] for x in thinkcal),
                             "median_dc_minus_out_plus_think": st.median(x[0] - (x[1] - x[2]) for x in thinkcal),
                             "median_think": st.median(x[2] for x in thinkcal), "median_output": st.median(x[1] for x in thinkcal)}
out["sessions"] = sessions
out["quota"] = quota[:6000]
out["compactions"] = comp_rows
out["first_c"] = {f"{k[0]}|{k[1]}": {"n": len(v), "median": st.median(v), "min": min(v), "max": max(v)} for k, v in sorted(first_c.items())}
out["hour_cost"] = {str(k): v for k, v in sorted(hour_cost.items())}
out["hour_sess"] = {str(k): len(v) for k, v in sorted(hour_sess.items())}
Path(A.out).write_text(json.dumps(out), encoding="utf-8")
print("replies", T["replies"], "weighted M", round(T["weighted"] / 1e6, 2), "out-first M", round(T["o_first"] / 1e6, 2), "out-max M", round(T["output"] / 1e6, 2))
