"""restart_tests.py: three tests on whether long Claude Code sessions should restart. Main sessions only, last 14 days, requestId deduped (ls_common.scan).
usage: python -I -X utf8 restart_tests.py > ../evidence/restart_tests.txt   (streams one file at a time; keeps only compact per-session tables)"""
import sys, re, random, statistics as st
sys.path.insert(0, "C:/Autotrade/brain/library/lean-study/pipeline")
import ls_common as L

random.seed(7)
P = L.PRICE
CROSS = 180_000
BINS = [(0, 50_000, "<50k"), (50_000, 100_000, "50-100k"), (100_000, 180_000, "100-180k"), (180_000, 300_000, "180-300k"), (300_000, 10**12, ">=300k")]
NOTE = ("brain/handoffs", "brain\\handoffs", "brain\\\\handoffs", "Exact next step", "Read and continue from", "continued from a previous conversation")
CORR = re.compile(r"\b(no[,.! ]|wrong|that's not|that is not|not what i|i said|i told you|don't|do not|stop|undo|revert|again|why did you|you forgot|you missed|incorrect|nope)", re.I)
REJECT = ("The user doesn't want", "[Request interrupted", "User rejected", "The user rejected")


def size(q):
    return q["i"] + q["w5"] + q["w1"] + q["r"]


def sessions():
    out = []
    for proj, f in L.files():
        if f.parent.name == "subagents":
            continue
        s = L.scan(proj, f)
        ev = s["ev"]
        reqs, errs, users, pos = [], {}, [], 0
        res = {e["id"]: e for e in ev if e["k"] == "res"}
        calls = []  # (req index, name, file, err, guard)
        first_users = [e["text"] for e in ev if e["k"] == "user"][:3]
        for e in ev:
            if e["k"] == "req":
                if e["ts"] < L.SINCE:
                    continue
                for (tid, nm, brief) in e["tools"]:
                    r = res.get(tid)
                    err = bool(r and r["err"] and not r["text"].startswith(REJECT))
                    guard = bool(r and r["err"] and "PreToolUse" in r["text"] and "hook" in r["text"].lower())
                    calls.append((len(reqs), nm, brief, err, guard))
                reqs.append(e)
            elif e["k"] == "user" and e["ts"] >= L.SINCE:
                users.append((len(reqs), e["typed"], e["text"]))
        if len(reqs) >= 5:
            out.append(dict(reqs=reqs, calls=calls, users=users, note=any(k in t for t in first_users for k in NOTE), sid=f.name))
    return out


def retries(calls):
    """Edit/MultiEdit calls whose previous Edit on the same file failed. Returns set of (req index) list."""
    last, out = {}, []
    for (ri, nm, fl, err, g) in calls:
        if nm in ("Edit", "MultiEdit"):
            if fl in last and last[fl]:
                out.append(ri)
            last[fl] = err
    return out


def binof(n):
    return next(i for i, (a, b, _) in enumerate(BINS) if a <= n < b)


def cf_cost(reqs, k, S, E, wprice):
    """Actual cost after crossing request k, and counterfactual cost of restart at k. wprice 1=5-min write, 2=1-h write."""
    C = size(reqs[k])
    act = cf = 0.0
    m = reqs[k]["model"]
    p = P.get(m, P["claude-opus-5-5"])
    cf += (S + E) * p[wprice] / 1e6  # cold write of new start plus re-exploration, all as cache writes
    for q in reqs[k + 1:]:
        pq = P.get(q["model"], P["claude-opus-5-5"])
        a = (q["i"] * pq[0] + q["w5"] * pq[1] + q["w1"] * pq[2] + q["r"] * pq[3] + q["o"] * pq[4]) / 1e6
        sz = size(q)
        new = max(sz - C + S + E, S + E)
        f = new / sz if sz else 1
        c = (q["i"] * pq[0] + q["w5"] * pq[1] + q["w1"] * pq[2] + q["r"] * pq[3]) * f / 1e6 + q["o"] * pq[4] / 1e6
        act += a
        cf += c
    return act, cf


def breakeven(reqs, k, S, w):
    lo, hi = -S + 1, 2_000_000
    a, _ = cf_cost(reqs, k, S, 0, w)
    if cf_cost(reqs, k, S, hi, w)[1] < a:
        return None
    for _ in range(50):
        mid = (lo + hi) / 2
        if cf_cost(reqs, k, S, mid, w)[1] < a:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def ci(vals, fn, n=1000):
    if not vals:
        return (float("nan"),) * 2
    bs = sorted(fn([random.choice(vals) for _ in vals]) for _ in range(n))
    return bs[int(.025 * n)], bs[int(.975 * n)]


def main():
    SS = sessions()
    out = []
    w = out.append
    w(f"restart_tests: {len(SS)} main sessions (>=5 requests), {sum(len(s['reqs']) for s in SS)} requests, last 14 days, requestId deduped, folders with 'Temp' skipped.")
    w("Prices $/M (in, 5m write, 1h write, read, out): " + "; ".join(f"{k.replace('claude-','')} {v}" for k, v in P.items()))
    w("Price check: Sonnet 5.5 cache read is $0.10/M here, in tools/cost_truth.py and in research2_official.md (since v2.1.296).")

    # ---------- Test 1
    w("\n=== TEST 1: restart break-even at 180k ===")
    starts = [size(s["reqs"][0]) for s in SS]
    w(f"First-request size over all sessions: median {st.median(starts):,.0f}, mean {st.mean(starts):,.0f} (n={len(starts)}). Given start sizes used: 6,378 and 11,874.")
    # re-exploration from real handoffs
    hs = [s for s in SS if s["note"] and len(s["reqs"]) >= 20]
    ot = [s for s in SS if not s["note"] and len(s["reqs"]) >= 20]

    def explore(s):
        r = s["reqs"][:20]
        growth = size(r[19]) - size(r[0])
        newtok = sum(q["i"] + q["w5"] + q["w1"] for q in r[1:])  # tokens first written to context in requests 2-20
        rd = sum(q["r"] for q in r)  # cache-read tokens in the first 20 requests
        return growth, newtok, rd, size(r[0])
    for lab, grp in (("started from handoff note", hs), ("ordinary starts", ot)):
        e = [explore(s) for s in grp]
        w(f"  {lab}: n={len(grp)}  median size req1 {st.median(x[3] for x in e):,.0f}; median context growth req1->req20 {st.median(x[0] for x in e):,.0f}; "
          f"median new tokens written req2-20 {st.median(x[1] for x in e):,.0f}; median cache-read tokens in first 20 requests {st.median(x[2] for x in e):,.0f}")
    if hs and ot:
        d_med = st.median(explore(s)[0] for s in hs) - st.median(explore(s)[0] for s in ot)
        d_new = st.median(explore(s)[1] for s in hs) - st.median(explore(s)[1] for s in ot)
        w(f"  handoff minus ordinary: growth {d_med:,.0f} tokens (median diff), new-written {d_new:,.0f} tokens. Measured start excess is the re-exploration estimate; b19_relearn.txt low case 10.5k (Read+Bash tokens, first 10 replies, handoff 12.4k vs 1.9k).")
        w("  Caution: 'started from note' is detected by note keywords in the first 3 user texts; handoff sessions also start larger because they load the note itself.")
    else:
        w("  not enough handoff-started sessions with 20 requests to measure.")

    cross = []
    for s in SS:
        r = s["reqs"]
        k = next((i for i, q in enumerate(r) if size(q) > CROSS), None)
        if k is not None and k < len(r) - 1:
            cross.append((s, k))
    w(f"\nSessions past {CROSS:,} with at least one request after the crossing: {len(cross)}; requests after crossing {sum(len(s['reqs']) - k - 1 for s, k in cross)}.")
    w("Method: actual = price paid for every request after the crossing request (in, writes, read, output at each request's own model price). Counterfactual = restart at the crossing: new start S tokens plus re-exploration E tokens, all priced as cache writes (cold-write premium: 5-min write rate; 1-h write rate shown as sensitivity), then each later request with the same output and same read/write/input shares but context lower by (crossing size - S - E), floored at S+E. The crossing request itself is paid in both. Not modelled: the first reply after restart, the fact that handoff writing costs tokens, any quality change.")
    for S in (6378, 11874):
        w(f"\n  Start size S = {S:,}")
        for wp, wl in ((1, "5-min write"), (2, "1-h write")):
            tot_a = sum(cf_cost(s["reqs"], k, S, 0, wp)[0] for s, k in cross)
            w(f"   [{wl}] actual paid after crossing, all {len(cross)} sessions: ${tot_a:,.2f}")
            for E in (10_000, 30_000, 60_000, 100_000):
                net = [cf_cost(s["reqs"], k, S, E, wp) for s, k in cross]
                a = sum(x[0] for x in net); c = sum(x[1] for x in net)
                diffs = [x[0] - x[1] for x in net]
                lo, hi = ci(diffs, sum)
                w(f"     E={E:>7,}: counterfactual ${c:,.2f}; saving ${a - c:,.2f} (95% session bootstrap {lo:,.2f} to {hi:,.2f}); sessions where restart cheaper {sum(d > 0 for d in diffs)}/{len(diffs)}")
            be = [breakeven(s["reqs"], k, S, wp) for s, k in cross]
            tot_be = None
            # pooled break-even: bisection on summed saving
            lo_, hi_ = 0, 3_000_000
            f = lambda E: sum(cf_cost(s["reqs"], k, S, E, wp)[0] - cf_cost(s["reqs"], k, S, E, wp)[1] for s, k in cross)
            if f(0) <= 0:
                w("     pooled break-even: restart does not pay even at E=0")
            elif f(hi_) > 0:
                w(f"     pooled break-even: above {hi_:,} tokens")
            else:
                for _ in range(40):
                    mid = (lo_ + hi_) / 2
                    if f(mid) > 0: lo_ = mid
                    else: hi_ = mid
                w(f"     pooled break-even E = {lo_:,.0f} tokens (restart pays if re-exploration is below this)")
            bev = [b for b in be if b is not None]
            if bev:
                w(f"     per-session break-even E: median {st.median(bev):,.0f}, quartiles {sorted(bev)[len(bev)//4]:,.0f} to {sorted(bev)[3*len(bev)//4]:,.0f}; {len(be) - len(bev)} sessions never break even in range")
    # ---------- Test 2
    w("\n\n=== TEST 2: failure signals by context bin (rate per 100 requests) ===")
    w("Failed tool call = tool_result is_error (user rejections and interrupts excluded; guard blocks included). Edit retry = Edit/MultiEdit on a file whose previous Edit failed. Typed correction = human-origin message matching a correction regex (no/wrong/don't/stop/I said/undo/again/why did you...), assigned to the bin of the request before it. Plugin buttons and meta messages are not typed.")
    rows = []
    for s in SS:
        n = [0] * 5; fl = [0] * 5; rt = [0] * 5; co = [0] * 5
        for q in s["reqs"]:
            n[binof(size(q))] += 1
        for (ri, nm, f_, err, g) in s["calls"]:
            if err: fl[binof(size(s["reqs"][ri]))] += 1
        for ri in retries(s["calls"]):
            rt[binof(size(s["reqs"][ri]))] += 1
        for (ri, typed, t) in s["users"]:
            if typed and CORR.search(t) and ri > 0:
                co[binof(size(s["reqs"][ri - 1]))] += 1
        rows.append(dict(n=n, sig=dict(failed=fl, retry=rt, corr=co), top=n[4] > 0, sid=s["sid"]))
    w("Sessions / requests per bin: " + "; ".join(f"{b[2]} {sum(r['n'][i] > 0 for r in rows)} sessions, {sum(r['n'][i] for r in rows)} req" for i, b in enumerate(BINS)))

    def pooled(rs, sg, i):
        n = sum(r["n"][i] for r in rs)
        return 100 * sum(r["sig"][sg][i] for r in rs) / n if n else float("nan")

    def fixed(rs, sg, i):
        """excess events over what each session's own overall rate predicts for its requests in this bin, per 100 requests."""
        n = ex = 0
        for r in rs:
            tn = sum(r["n"])
            rate = sum(r["sig"][sg]) / tn if tn else 0
            n += r["n"][i]
            ex += r["sig"][sg][i] - rate * r["n"][i]
        return 100 * ex / n if n else float("nan")
    def table(rs, title):
        w(f"\n{title}  ({len(rs)} sessions)")
        for sg in ("failed", "retry", "corr"):
            w(f"  {sg}:")
            for i, b in enumerate(BINS):
                ns = [r for r in rs if r["n"][i] > 0]
                if not ns:
                    w(f"    {b[2]:>9}: n=0"); continue
                a = pooled(rs, sg, i); lo, hi = ci(ns, lambda x: pooled(x, sg, i))
                fx = fixed(rs, sg, i); flo, fhi = ci(rs, lambda x: fixed(x, sg, i))
                w(f"    {b[2]:>9}: n_req={sum(r['n'][i] for r in rs):>5} n_sess={len(ns):>3} events={sum(r['sig'][sg][i] for r in rs):>4}  raw {a:6.2f} [{lo:5.2f},{hi:5.2f}]  session-fixed-effect excess {fx:+6.2f} [{flo:+5.2f},{fhi:+5.2f}]")
    table(rows, "All sessions")
    top = [r for r in rows if r["top"]]
    table(top, "Only sessions that reach the >=300k bin")
    top2 = [r for r in rows if r["n"][3] > 0]
    table(top2, "Only sessions that reach the 180-300k bin or higher (n>0 in 180-300k)")
    w("Intervals are 95% percentile bootstrap over sessions (1000 resamples). Fixed-effect excess = events minus the session's own overall rate times its requests in the bin, per 100 requests; zero means no worse than the session's own average.")

    # ---------- Test 3
    w("\n\n=== TEST 3: rule slips around a handoff ===")
    w("Handoff event = a user row with text exactly 'handoff' whose origin is plugin max-buttons (Max's button, sent by the plugin, not typed). Human-typed 'handoff' mentions and the mod's 'handoff watch' meta rows are NOT counted as events. 10 requests before vs the 10 requests from the handoff on, same session.")
    tot = dict(before=dict(n=0, failed=0, retry=0, corr=0, guard=0), after=dict(n=0, failed=0, retry=0, corr=0, guard=0))
    # need raw handoff positions: rescan quickly
    hand = {}
    import json
    for proj, f in L.files():
        if f.parent.name == "subagents": continue
        pos = 0
        lst = []
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"type":"assistant"' in line.replace(" ", "") and '"usage"' in line:
                pass
            if 'handoff' not in line[:3000] or 'max-buttons' not in line[:3000]:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            m = r.get("message") or {}
            c = m.get("content")
            if isinstance(c, list):
                c = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
            if r.get("type") == "user" and isinstance(c, str) and c.strip() == "handoff" and (r.get("origin") or {}).get("name") == "max-buttons":
                lst.append(L.TS(r["timestamp"]))
        if lst:
            hand[f.name] = lst
    nev = 0; per = []
    for s in SS:
        if s["sid"] not in hand: continue
        r = s["reqs"]
        for t in hand[s["sid"]]:
            H = sum(1 for q in r if q["ts"] < t)
            if H < 1: continue
            nev += 1
            ret = retries(s["calls"])
            row = {}
            for lab, a, b in (("before", max(0, H - 10), H), ("after", H, min(len(r), H + 10))):
                call = [c for c in s["calls"] if a <= c[0] < b]
                row[lab] = dict(n=b - a, failed=sum(c[3] for c in call), retry=sum(1 for x in ret if a <= x < b),
                                corr=sum(1 for (ri, ty, tx) in s["users"] if ty and CORR.search(tx) and a < ri <= b), guard=sum(c[4] for c in call))
            per.append(row)
    w(f"Handoff events found in main sessions in range: {nev}  (sessions: {len(hand)}).")
    for lab in ("before", "after"):
        ag = {k: sum(r[lab][k] for r in per) for k in ("n", "failed", "retry", "corr", "guard")}
        w(f"  {lab}: requests {ag['n']}; failed tool calls {ag['failed']}; edit retries {ag['retry']}; typed corrections {ag['corr']}; guard blocks (PreToolUse hook errors) {ag['guard']}")
        if ag["n"]:
            w("     per 100 requests: " + ", ".join(f"{k} {100 * ag[k] / ag['n']:.2f}" for k in ("failed", "retry", "corr", "guard")))
    if per:
        for k in ("failed", "retry", "corr", "guard"):
            d = [r["after"][k] - r["before"][k] for r in per]
            lo, hi = ci(d, lambda x: sum(x) / len(x))
            w(f"  paired mean after-minus-before {k} per event: {sum(d)/len(d):+.2f} [{lo:+.2f},{hi:+.2f}] (n={len(d)} events; events in one session are not independent)")
    print("\n".join(out))


main()
