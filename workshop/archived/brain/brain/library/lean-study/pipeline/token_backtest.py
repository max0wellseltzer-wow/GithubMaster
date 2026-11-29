"""Token backtest: test token-saving claims against our own session transcripts (Max, 2026-10-31).

A tip is a trading edge: its claimed saving is a hypothesis. Replay every recorded session reply by reply, first check
the replay comes close to the real bill (the no-change run prints its own error), then re-price the same sessions under
each what-if. Train and test windows are separate; trust a saving only if it survives the test window and is bigger
than the difference between scenarios that should tie. It prices tokens, never quality: a saving says nothing about
whether the work would still have come out right.

Weights are in input-token units of Opus and Sonnet 5.5, from the price page and two receipts that fit it exactly
($4 input, $8 1 h write, $0.20 read, $20 output): read 0.05, main-session write 2 (1 h cache), subagent write 1.25
(5 min cache), output 5. tools/usage_meter.py keeps its old read weight of 0.1 so its 16-day comparison stays like for
like. Fable 5.1 costs 2.5x these per token, except reads, 1.25x. Item sizes are characters / 4.

    python tools/token_backtest.py scan --since 2026-10-24 --out traces.pkl     # transcripts to compact traces
    python tools/token_backtest.py run traces.pkl --split 2026-10-29 --until 2026-10-31T05:30:00
    python tools/token_backtest.py selftest

Results and how to read them: brain/ideas/2026-10-31_lean-protocol.md. Add a new tip as one more scen() or split() line.
"""
import argparse, json, pickle, re, sys
from collections import defaultdict
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
READ, WRITE, SUB_WRITE, OUT = 0.05, 2.0, 1.25, 5.0   # Opus and Sonnet 5.5: read 0.05x; main 1 h write 2x; subagent 5 min write 1.25x
HOUR = 3600.0
# Transcript records of what the session started with: part of the first reply's context, never new growth.
BOOKKEEPING = {"prompt_snapshot", "skill_listing", "deferred_tools_record", "deferred_tools_delta", "agent_listing_delta",
               "mcp_instructions_delta", "environment"}
NOT_TOOL = ("user", "reminder", "att:")


def ts_of(s):
    from datetime import datetime
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return None


def bash_class(cmd):
    c = (cmd or "").strip()
    c = re.sub(r'^(cd\s+\S+\s*(&&|;)\s*|[A-Z_]+=\S+\s+)+', "", c)
    m = re.match(r"(git\s+\w+|gh\s+\w+|python\s+-m\s+\w+|python\S*|pytest|grep|rg|find|ls|cat|head|tail|sed|awk|powershell\S*|\.?/?\S+)", c)
    w = (m.group(1) if m else "other").lower()
    if "pytest" in c[:80] or "check.bat" in c[:80] or "check_all" in c[:80]:
        return "tests"
    if w.startswith("git "):
        return w
    if w.startswith("gh "):
        return "gh"
    if w in ("grep", "rg", "find", "ls", "cat", "head", "tail", "sed", "awk"):
        return "shell-read"
    if w.startswith("python"):
        return "python"
    return "other"


def text_size(content):
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        n = 0
        for b in content:
            if isinstance(b, dict):
                if b.get("type") == "image":
                    n += 6000
                else:
                    n += len(b.get("text") or "") or len(json.dumps(b)) // 2
            else:
                n += len(str(b))
        return n
    return 0


def scan_file(f):
    """One transcript -> list of replies; each is [ts, ctx, write, read, input, output, items], items = [(kind, tokens)]."""
    names, pending, replies, seen = {}, [], [], {}
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            msg = row.get("message") or {}
            content = msg.get("content")
            if row.get("type") == "assistant" or msg.get("role") == "assistant":
                if isinstance(content, list):
                    for b in content:
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            nm = b.get("name", "?")
                            if nm == "Bash":
                                nm = "Bash:" + bash_class((b.get("input") or {}).get("command"))
                            names[b.get("id")] = nm
                u, mid = msg.get("usage"), msg.get("id")
                if isinstance(u, dict) and mid:
                    w = u.get("cache_creation_input_tokens", 0) or 0
                    r = u.get("cache_read_input_tokens", 0) or 0
                    i = u.get("input_tokens", 0) or 0
                    o = u.get("output_tokens", 0) or 0
                    if mid in seen:
                        rep = replies[seen[mid]]
                        rep[5] = max(rep[5], o)
                    else:
                        seen[mid] = len(replies)
                        replies.append([ts_of(row.get("timestamp", "")), i + w + r, w, r, i, o, pending])
                        pending = []
            elif row.get("type") == "user" or msg.get("role") == "user":
                if isinstance(content, list):
                    for b in content:
                        if not isinstance(b, dict):
                            continue
                        if b.get("type") == "tool_result":
                            kind = names.get(b.get("tool_use_id"), "tool:?")
                            pending.append((kind, text_size(b.get("content")) // 4))
                        elif b.get("type") == "text":
                            t = b.get("text") or ""
                            pending.append(("reminder" if "<system-reminder>" in t else "user", len(t) // 4))
                elif isinstance(content, str):
                    pending.append(("reminder" if "<system-reminder>" in content else "user", len(content) // 4))
            elif row.get("type") == "attachment":
                k = (row.get("attachment") or {}).get("type", "?")
                if k not in BOOKKEEPING:
                    pending.append(("att:" + k, len(line) // 4))
    return replies


def cmd_scan(a):
    since = ts_of(a.since + "T00:00:00+00:00")
    out, n, bad = [], 0, 0
    for f in PROJECTS.rglob("*.jsonl"):
        try:
            if f.stat().st_mtime < since:
                continue
            reps = [r for r in scan_file(f) if r[0] and r[0] >= since]
        except OSError:
            bad += 1
            continue
        if len(reps) >= 1:
            out.append({"file": f.stem, "sub": "subagents" in str(f), "reps": reps})
            n += len(reps)
    pickle.dump(out, open(a.out, "wb"))
    print(f"traces {len(out)} replies {n} unreadable {bad}")


def W(t):
    return SUB_WRITE if t["sub"] else WRITE


def actual(reps, write=WRITE):
    return sum(r[2] * write + r[3] * READ + r[4] + r[5] * OUT for r in reps)


def segments(reps):
    """Split where the context falls by 30%+ (compaction, /clear): each segment is one continuous context."""
    segs, cur = [], []
    for r in reps:
        if cur and r[1] < 0.7 * cur[-1][1]:
            segs.append(cur)
            cur = []
        cur.append(r)
    if cur:
        segs.append(cur)
    return segs


def attribute(traces, tot):
    """Lifetime cost of whatever enters the context: one write plus a read on every later reply until the context ends."""
    life, raw, cnt = defaultdict(float), defaultdict(float), defaultdict(int)
    for t in traces:
        w = W(t)
        for seg in segments(t["reps"]):
            n = len(seg)
            suffix = [0.0] * (n + 1)
            for i in range(n - 1, -1, -1):
                r = seg[i]
                cold = r[1] > 5000 and r[3] < 0.2 * r[1] and i > 0
                suffix[i] = suffix[i + 1] + (w if cold else READ)
            b = seg[0][1]
            k = "START (sub)" if t["sub"] else "START (main)"
            life[k] += b * (w + suffix[1])
            raw[k] += b
            cnt[k] += 1
            for i, r in enumerate(seg):
                if i:
                    for kind, tok in r[6]:
                        life[kind] += tok * (w + suffix[i + 1])
                        raw[kind] += tok
                        cnt[kind] += 1
                life["model output (5x + lifetime)"] += r[5] * (OUT + suffix[i + 1])
                raw["model output (5x + lifetime)"] += r[5]
                cnt["model output (5x + lifetime)"] += 1
    print("\nATTRIBUTION: what enters the context, and what it costs over its whole life")
    print(f"{'kind':32}{'count':>8}{'tok(M)':>9}{'life(M)':>9}{'share':>7}{'avg tok':>9}{'x per tok':>10}")
    rows = sorted(life.items(), key=lambda kv: -kv[1])
    for k, v in rows[:a_top]:
        print(f"{k[:31]:32}{cnt[k]:8}{raw[k]/1e6:9.2f}{v/1e6:9.2f}{v/tot*100:6.1f}%{raw[k]/max(cnt[k],1):9.0f}{v/max(raw[k],1):10.1f}")
    print(f"attributed {sum(life.values())/1e6:.1f} M of actual {tot/1e6:.1f} M (estimates are chars/4)")


def replay(seg, reset_at=None, restart=None, penalty=0, shrink=None, cold_mode="rewrite", ping_h=None, big=None, base_cut=0, out_mult=1.0, write=WRITE):
    """Re-price one segment. reset_at: max replies per context; restart: context after a reset (None = keep the real start).
    shrink(kind, tok)->tok lowers what enters. big=(thresh, min_remaining, digest): large results go to a subagent.
    base_cut: tokens off the fixed start of every context. out_mult: multiplies output tokens (effort)."""
    base = max(seg[0][1] - base_cut, 1000)
    start = restart if restart is not None else base
    ctx, cost, age, prev_ts = base, base * write + seg[0][4] + seg[0][5] * OUT * out_mult, 1, seg[0][0]
    n = len(seg)
    for i in range(1, n):
        r = seg[i]
        real_new = max(r[1] - seg[i - 1][1], 0)
        items = r[6]
        est = sum(t for _, t in items)
        cut = 0
        extra = 0
        for kind, tok in items:
            nt = tok
            if shrink:
                nt = shrink(kind, tok)
            if big and tok >= big[0] and n - i >= big[1] and not kind.startswith(("Agent", "Task") + NOT_TOOL):
                extra += 8000 * SUB_WRITE + tok * SUB_WRITE + tok * READ * 2 + big[2] * OUT
                nt = big[2]
            cut += tok - nt
        new = max(real_new - min(cut, real_new), 0)
        gap = (r[0] - prev_ts) if (r[0] and prev_ts) else 0
        prev_ts = r[0]
        if reset_at and age >= reset_at:
            cost += (start + penalty) * write
            ctx, age = start + penalty, 0
        really_cold = r[1] > 5000 and r[3] < 0.2 * r[1]
        cold = gap > HOUR or really_cold
        if gap > HOUR and ping_h and gap <= ping_h * HOUR:
            pings = int(gap // (55 * 60))
            cost += pings * (ctx * READ + 300 * OUT)
            cold = False
        if cold and cold_mode == "reset" and gap > HOUR:
            cost += start * write
            ctx = start
            age = 0
        elif cold:
            cost += ctx * write
        else:
            cost += ctx * READ
        cost += new * write + r[4] + r[5] * OUT * out_mult + extra
        ctx += new
        age += 1
    return cost


def run_all(traces, **kw):
    return sum(replay(s, write=W(t), **kw) for t in traces for s in segments(t["reps"]))


def cmd_run(a):
    global a_top
    a_top = a.top
    traces = pickle.load(open(a.traces, "rb"))
    split = ts_of(a.split + "T00:00:00+00:00")
    def part(lo, hi):
        o = []
        for t in traces:
            reps = [r for r in t["reps"] if lo <= r[0] < hi]
            if reps:
                o.append({"file": t["file"], "sub": t["sub"], "reps": reps})
        return o
    until = ts_of(a.until + "+00:00") if a.until else 1e12
    traces = part(0, until)
    train, test = part(0, split), part(split, until)
    allreps = [r for t in traces for r in t["reps"]]
    tot = sum(actual(t["reps"], W(t)) for t in traces)
    print(f"REPLAY replies {len(allreps)} sessions+subagents {len(traces)}; actual {tot/1e6:.1f} M weighted")
    for lbl, tr in (("train", train), ("test", test)):
        act = sum(actual(t["reps"], W(t)) for t in tr)
        rp = run_all(tr)
        n = sum(len(t["reps"]) for t in tr)
        print(f"{lbl}: replies {n}, actual {act/1e6:.1f} M, no-change replay {rp/1e6:.1f} M ({(rp/act-1)*100:+.1f}%: the replay's own error)")
    attribute(traces, tot)
    segs = [s for t in traces for s in segments(t["reps"])]
    lens = sorted(len(s) for s in segs)
    print(f"\nSEGMENTS {len(segs)}; replies per context median {lens[len(lens)//2]}, p90 {lens[int(len(lens)*.9)]}, max {lens[-1]}")
    peak = sorted(max(r[1] for r in s) for s in segs)
    print(f"peak context median {peak[len(peak)//2]//1000}k, p90 {peak[int(len(peak)*.9)]//1000}k, max {peak[-1]//1000}k")
    mains = [t for t in traces if not t["sub"]]
    print(f"main sessions: {actual([r for t in mains for r in t['reps']])/tot*100:.0f}% of cost")
    colds = [(r[1]) for s in segs for i, r in enumerate(s) if i and r[1] > 5000 and r[3] < 0.2 * r[1]]
    print(f"cold rewrites {len(colds)}, cost {sum(colds)*WRITE/1e6:.1f} M ({sum(colds)*WRITE/tot*100:.1f}%)")

    def scen(name, **kw):
        res = []
        for tr in (train, test):
            base, sim = run_all(tr), run_all(tr, **kw)
            res.append((base - sim) / base * 100 if base else 0)
        print(f"{name:60}{res[0]:+7.1f}%{res[1]:+7.1f}%")
    print(f"\nCOUNTERFACTUALS (saving against the no-change replay){'':8}{'train':>7}{'test':>8}")
    for N in (15, 25, 40, 60, 100, 150):
        for start, pen in ((30000, 3000), (30000, 15000), (30000, 40000)):
            scen(f"fresh context every {N} replies, start {start//1000}k + {pen//1000}k re-learning", reset_at=N, restart=start, penalty=pen)
    def f(ratio, prefixes):
        return lambda k, t: int(t * (1 - ratio)) if k.startswith(prefixes) else t
    B = ("Bash",)
    scen("Bash output 60% smaller (RTK low claim)", shrink=f(.6, B))
    scen("Bash output 90% smaller (RTK high claim)", shrink=f(.9, B))
    scen("git+tests output 80% smaller only", shrink=f(.8, ("Bash:git", "Bash:tests")))
    scen("every tool result capped at 2k tokens", shrink=lambda k, t: min(t, 2000) if not k.startswith(NOT_TOOL) else t)
    scen("every tool result capped at 5k tokens", shrink=lambda k, t: min(t, 5000) if not k.startswith(NOT_TOOL) else t)
    scen("Read results 50% smaller (code graph, slices)", shrink=f(.5, ("Read",)))
    scen("reminders and attachments 50% smaller", shrink=f(.5, ("reminder", "att:")))
    scen("tool results 94.6% smaller (the video's headline number)", shrink=lambda k, t: int(t * .054) if not k.startswith(NOT_TOOL) else t)

    def split(name, main_kw, sub_kw):
        res = []
        for tr in (train, test):
            m, s = [t for t in tr if not t["sub"]], [t for t in tr if t["sub"]]
            base = run_all(m) + run_all(s)
            sim = run_all(m, **main_kw) + run_all(s, **sub_kw)
            res.append((base - sim) / base * 100 if base else 0)
        print(f"{name:60}{res[0]:+7.1f}%{res[1]:+7.1f}%")
    print("\nLEAN LEVERS (main sessions and subagents priced separately)")
    split("main sessions start 10k smaller", {"base_cut": 10000}, {})
    split("main sessions start 20k smaller (narrow agent)", {"base_cut": 20000}, {})
    split("subagents start 20k smaller", {}, {"base_cut": 20000})
    split("subagents start 35k smaller (46k to about 10k)", {}, {"base_cut": 35000})
    split("medium effort, subagents only, output x0.41", {}, {"out_mult": .41})
    split("medium effort, main and subagents, output x0.41", {"out_mult": .41}, {"out_mult": .41})
    split("medium effort, main and subagents, output x0.7 (cautious)", {"out_mult": .7}, {"out_mult": .7})
    both = {"base_cut": 20000, "out_mult": .7}
    split("combo: main 20k smaller + output x0.7; subs 35k + x0.41", both, {"base_cut": 35000, "out_mult": .41})
    split("combo above + cold return resets to 30k", {**both, "cold_mode": "reset", "restart": 30000}, {"base_cut": 35000, "out_mult": .41})
    for th, rem in ((3000, 10), (5000, 10), (10000, 10), (5000, 30), (10000, 30)):
        scen(f"results >={th//1000}k go to a subagent when >={rem} replies remain", big=(th, rem, 300))
    scen("cold return: reset to 30k instead of re-writing all", cold_mode="reset", restart=30000)
    scen("cold return: keep warm with pings if back within 4 h", ping_h=4)
    scen("cold return: keep warm with pings if back within 12 h", ping_h=12)
    print("\nCOLD/GAP TABLE: gaps over 1 h inside a context")
    bins = defaultdict(lambda: [0, 0.0])
    for s in segs:
        for i in range(1, len(s)):
            if s[i][0] and s[i - 1][0]:
                g = (s[i][0] - s[i - 1][0]) / HOUR
                if g > 1:
                    b = "1-2h" if g < 2 else "2-4h" if g < 4 else "4-12h" if g < 12 else "12h+"
                    bins[b][0] += 1
                    bins[b][1] += s[i - 1][1]
    for b, (c, tok) in sorted(bins.items()):
        print(f"  {b:6} count {c:4}  context re-billed {tok/1e6:6.2f} M tok = {tok*WRITE/1e6:6.1f} M weighted")


def cmd_selftest(_):
    """A made-up session whose bill is known exactly: the no-change replay must match it, and each cut must lower it."""
    ctx, t = 10000, 1000.0
    reps = [[t, ctx, ctx, 0, 0, 100, []]]
    for _i in range(30):
        t += 60
        reps.append([t, ctx + 500, 500, ctx, 0, 100, [("Bash:other", 500)]])
        ctx += 500
    tr = {"file": "x", "sub": False, "reps": reps}
    act = actual(reps)
    assert abs(run_all([tr]) - act) / act < 0.001, "no-change replay must equal the bill"
    assert run_all([tr], shrink=lambda k, n: 0) < act
    assert run_all([tr], out_mult=0.5) < act
    assert run_all([tr], base_cut=5000) < act
    assert run_all([{**tr, "sub": True}]) < act, "a subagent write costs less"
    assert len(segments(reps + [[t + 60, 3000, 3000, 0, 0, 10, []]])) == 2, "a context drop starts a new segment"
    assert bash_class("git status --short") == "git status" and bash_class("python -m pytest -q") == "tests"
    print("selftest PASSED")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("--since", required=True); s.add_argument("--out", required=True)
    r = sub.add_parser("run"); r.add_argument("traces"); r.add_argument("--split", required=True); r.add_argument("--top", type=int, default=22); r.add_argument("--until")
    sub.add_parser("selftest")
    a = p.parse_args()
    {"scan": cmd_scan, "run": cmd_run, "selftest": cmd_selftest}[a.cmd](a)
