"""goal_70: payback line. Study spend (sessions whose work is token-saving, last 14 days) vs forward saving from the start trim.
Classification is a KEYWORD RULE on the first 3 typed messages of each main session (label: rule, not hand-read), plus OVERRIDE.
Helper (subagent) spend counts with its parent session. Bench/test transcripts in Temp folders are added as a separate line.
usage: python goal_70.py"""
import re, collections, pathlib, json
from lean_common import *
TRIM = 5219            # tokens saved per start (11,874 -> 6,655), evidence/trim_start.txt
KW = re.compile(r"token|usage|lean\b|context window|cutting down|\bmcp\b|savings|cache|less tokens|waste|effort-optim|context-audit|limit", re.I)
OVERRIDE = {"1758d721": False, "aa34c23a": False, "4723a0fd": False, "dd4bf7d7": False, "ae687dae": False, "946c83a1": True}  # hand corrections after reading the top-40 list (keyword hit on "limit"/"mcp" but not token work; and the lean-job continuation)
sess = collections.defaultdict(lambda: {"usd": 0.0, "typed": [], "req": 0, "first": None})
starts = []            # (ts, model, is_main, u of first request)
reqs_by_file = {}
later = []             # (model) every non-first request
firstseen = set()
for r in load():
    s = sess[r["sid"]]
    if r["k"] == "u":
        t = typed_text(r)
        if t and len(s["typed"]) < 3: s["typed"].append(re.sub(r"\s+", " ", t)[:200])
        continue
    if r["u"] is None: continue
    s["usd"] += usd(r["model"], r["u"]); s["req"] += 1
    key = (r["sid"], r["main"])
    # a helper has its own transcript file but we only keep sid (parent); helpers' first request = any request whose
    # ts is the first per (sid, main, model-run) -- approximated below by file-level start counted in goal via 'rid' order.
    reqs_by_file.setdefault((r["sid"], r["main"], r.get("pj")), []).append(r)
T = sum(v["usd"] for v in sess.values())
cls = {}
for sid, v in sess.items():
    c = bool(KW.search(" ".join(v["typed"])))
    cls[sid] = OVERRIDE.get(sid[:8], c)
study = sum(v["usd"] for sid, v in sess.items() if cls[sid])
# test/bench transcripts in Temp folders (not in extract): sum directly
ROOT = pathlib.Path.home() / ".claude/projects"
tmp = 0.0; tmp_n = 0; seen = set()
for d in ROOT.iterdir():
    if d.is_dir() and "Temp" in d.name:
        for f in d.rglob("*.jsonl"):
            tmp_n += 1
            for line in f.open(encoding="utf-8", errors="replace"):
                if '"type":"assistant"' not in line or len(line) > 3_000_000: continue
                try: e = json.loads(line)
                except ValueError: continue
                if e.get("timestamp", "0") < "2026-10-18": continue
                rid = e.get("requestId") or (e.get("message") or {}).get("id")
                if rid in seen: continue
                seen.add(rid); m = e.get("message") or {}; raw = m.get("usage") or {}
                w1 = (raw.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0) or 0
                u = {"in": raw.get("input_tokens", 0) or 0, "w1": w1, "w5": max((raw.get("cache_creation_input_tokens", 0) or 0) - w1, 0),
                     "r": raw.get("cache_read_input_tokens", 0) or 0, "o": raw.get("output_tokens", 0) or 0}
                tmp += usd(m.get("model"), u)
# starts: first request of each transcript file group. Extract has (sid, main) groups; helpers are many files per sid, so
# recount starts directly from files.
from lean_extract import files, CUT
import time
floor = time.mktime(time.strptime(CUT, "%Y-%m-%d"))
n_main = n_help = 0; w_start_usd = 0.0; r_later_usd = 0.0; later_n = 0; seen2 = set()
start_models = collections.Counter()
for proj, f, main, sid in files():
    if f.stat().st_mtime < floor: continue
    first = True
    for line in f.open(encoding="utf-8", errors="replace"):
        if '"type":"assistant"' not in line or len(line) > 3_000_000: continue
        try: e = json.loads(line)
        except ValueError: continue
        if e.get("timestamp", "0") < CUT: continue
        m = e.get("message") or {}; rid = e.get("requestId") or m.get("id")
        if rid in seen2: continue
        seen2.add(rid); raw = m.get("usage") or {}
        p = pr(m.get("model"))
        if first:
            first = False
            w1 = (raw.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0) or 0
            w = raw.get("cache_creation_input_tokens", 0) or 0
            rate = p[2] if w1 * 2 > w else p[1]
            w_start_usd += TRIM * rate / 1e6; start_models[(m.get("model") or "?")[:20]] += 1
            if main: n_main += 1
            else: n_help += 1
        else:
            r_later_usd += TRIM * p[3] / 1e6; later_n += 1
wk = 2.0
sv_start = w_start_usd / wk; sv_later = r_later_usd / wk
out = []
out.append("goal 70 payback line (window 2026-10-18..2026-11-01, 14 days; list prices; dedupe on requestId)")
out.append(f"all sessions in window: {len(sess)}, list spend ${T:,.0f} (excl. Temp-folder test transcripts)")
out.append(f"classified token-saving by keyword rule on first 3 typed messages (rule, not hand-read; false positives possible): {sum(cls.values())} sessions, ${study:,.0f} = {study/T:.0%}")
out.append(f"Temp-folder bench/test transcripts: {tmp_n} files, ${tmp:,.0f} (study spend too; see goal 50)")
out.append(f"study spend total = ${study + tmp:,.0f}  (this job's own spend is only partly flushed; add a few dollars)")
out.append("")
out.append(f"starts in window: {n_main} main sessions + {n_help} helper starts = {n_main+n_help} -> {(n_main+n_help)/wk:.0f} per week")
out.append(f"later requests in window: {later_n} -> {later_n/wk:.0f} per week")
out.append(f"forward saving per week, start write: {TRIM} tok x starts x each start's own model write rate (1h rate when most of the write was 1h) = ${sv_start:,.2f}")
out.append(f"forward saving per week, every later request at read price: {TRIM} tok x later requests x read rate = ${sv_later:,.2f}")
tot = sv_start + sv_later
out.append(f"total forward saving ${tot:,.2f} per week; payback = {(study+tmp)/tot:,.1f} weeks" if tot else "no saving")
out.append(f"  (start-only, ignoring later reads: {(study+tmp)/sv_start:,.0f} weeks)")
out.append("")
out.append("Assumptions: (1) the trim cuts 5,219 tokens from every start, incl. helpers, as measured on one config (trim_start.txt; 'live 6655 ok False' in that file means the live check did not confirm).")
out.append("(2) next 14 days look like the last 14 (starts and requests per week). (3) the trimmed text stays in the cached prefix, so each later request saves it at read price; cache misses would rewrite it at write price (more saving, not counted).")
out.append("(4) the saving applies from 2026-11-01 only; no past saving. (5) plan allowance is not dollars: this is list-price equivalent. (6) Other measured savings are not included (none were given).")
out.append("(7) spend counts every request of classified sessions, even work not about tokens in those sessions; keyword rule may over- or under-include.")
out.append("")
out.append("classified token-saving sessions (top 25 by spend) and top unclassified, for checking:")
for sid, v in sorted(sess.items(), key=lambda kv: -kv[1]["usd"])[:40]:
    out.append(f"  {'S' if cls[sid] else '-'} ${v['usd']:6.0f} {sid[:8]} | {' // '.join(v['typed'])[:200]}")
pathlib.Path(EVID / "goal_70.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out[:16]))
