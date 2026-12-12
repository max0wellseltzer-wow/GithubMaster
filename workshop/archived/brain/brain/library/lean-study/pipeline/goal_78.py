"""goal_78: write-only memory. Files directly in brain/handoffs, brain/ideas, brain/savings (top level only; sub-folders skipped, and the
packet_2026-11-01_946c83a1 folder is never opened). A file is READ if, after its creation time and outside the session that wrote it, a main-session
or helper tool call Reads that path (Read tool) or mentions its file name in a Grep pattern/path or a Bash command (grep/cat/head/sed etc).
Reads in the last 14 days only, from the extract (Bash commands cut at 1500 chars). Limits: a handoff injected by a hook or pasted by Max
as text (not a tool call) is not seen; Max opening a file himself is not seen; names mentioned in a long command past 1500 chars are missed.
Writing cost: for each request whose Write/Edit calls touch these folders, the request's output tokens x (this file's chars / all Write+Edit chars in the request),
priced at that model's output rate; chars/4 given as a cross-check. Notes that arrived by copy hook or shell (no Write call) have no cost here.
usage: python goal_78.py"""
import os, re, json, collections, datetime
from lean_common import *
BR = "C:/Autotrade/brain"
FOLD = {"handoffs": BR + "/handoffs", "ideas": BR + "/ideas", "savings": BR + "/savings"}
files = {}
for fo, d in FOLD.items():
    for n in os.listdir(d):
        p = d + "/" + n
        if os.path.isfile(p) and n.endswith(".md") and n != "INDEX.md":
            files[p.lower()] = {"fo": fo, "name": n, "ctime": datetime.datetime.fromtimestamp(os.stat(p).st_ctime, datetime.timezone.utc).isoformat(), "size": os.path.getsize(p),
                                "reads": 0, "mentions": 0, "writes": 0, "wtok": 0.0, "wusd": 0.0, "wc4": 0.0, "readers": set(), "wsess": set()}
byname = {v["name"].lower(): k for k, v in files.items()}
def norm(p): return (p or "").replace("\\", "/").lower()
seqs = sequences()
# helper transcripts' tool calls are not in sequences() (main only): read the extract for them too
helper_calls = []
for r in load():
    if r["k"] == "a" and not r["main"]:
        for nm, inp in r["tools"]: helper_calls.append((r["sid"], r["ts"], nm, inp, r["model"], r["u"]))
def handle(sid, ts, nm, inp):
    hit = None
    if nm in ("Read",):
        k = norm(inp.get("p"))
        if k in files: hit = (k, "reads")
    elif nm in ("Grep", "Bash", "PowerShell"):
        blob = norm((inp.get("pat") or "") + " " + (inp.get("p") or "") + " " + (inp.get("g") or "") + " " + (inp.get("cmd") or ""))
        for n, k in byname.items():
            if n in blob or k in blob:
                if ts > files[k]["ctime"] and sid not in files[k]["wsess"]:
                    files[k]["mentions"] += 1; files[k]["readers"].add(sid)
        return
    if hit and ts > files[hit[0]]["ctime"]:
        files[hit[0]][hit[1]] += 1; files[hit[0]]["readers"].add(sid)
# pass 1: writes (so wsess is known)
for sid, ev in seqs.items():
    for e in ev:
        if e["k"] != "a": continue
        tot = sum(inp.get("clen") or 0 for nm, inp in e["tools"] if nm in ("Write", "Edit")) or 1
        for nm, inp in e["tools"]:
            if nm in ("Write", "Edit"):
                k = norm(inp.get("p"))
                if k in files:
                    f = files[k]; f["writes"] += 1; f["wsess"].add(sid)
                    share = (inp.get("clen") or 0) / tot
                    f["wtok"] += e["o"] * share; f["wc4"] += (inp.get("clen") or 0) / 4
                    f["wusd"] += e["o"] * share * pr(e["model"])[4] / 1e6
# pass 2: reads / mentions by anyone other than the writing session
for sid, ev in seqs.items():
    for e in ev:
        if e["k"] == "a":
            for nm, inp in e["tools"]:
                if nm in ("Write", "Edit"): continue
                handle(sid, e["ts"], nm, inp)
for sid, ts, nm, inp, md, u in helper_calls:
    if nm not in ("Write", "Edit"): handle(sid, ts, nm, inp)
out = ["goal 78 write-only memory (window 2026-10-18..2026-11-01; top-level files of brain/handoffs, ideas, savings; see docstring for limits)"]
tot_unread_tok = tot_unread_usd = 0.0
for fo in FOLD:
    fs = [v for v in files.values() if v["fo"] == fo]
    rd = [v for v in fs if v["reads"]]; mn = [v for v in fs if v["mentions"] and not v["reads"]]; no = [v for v in fs if not v["reads"] and not v["mentions"]]
    wr = [v for v in fs if v["writes"]]
    out.append(f"{fo}: {len(fs)} files; read by Read tool in a later/other session: {len(rd)} ({len(rd)/max(len(fs),1):.0%}); only grep/cat mention: {len(mn)}; never touched again: {len(no)} ({len(no)/max(len(fs),1):.0%})")
    out.append(f"   files with a Write/Edit call in the window: {len(wr)}; output tokens spent on them: {sum(v['wtok'] for v in wr):,.0f} (chars/4 check {sum(v['wc4'] for v in wr):,.0f}), list ${sum(v['wusd'] for v in wr):.2f}")
    un = [v for v in wr if not v["reads"] and not v["mentions"]]
    out.append(f"   of those, never read or mentioned later: {len(un)} files, {sum(v['wtok'] for v in un):,.0f} output tokens, ${sum(v['wusd'] for v in un):.2f}; bytes of all never-touched files {sum(v['size'] for v in no):,}")
    tot_unread_tok += sum(v["wtok"] for v in un); tot_unread_usd += sum(v["wusd"] for v in un)
out.append(f"TOTAL written and never read/mentioned: {tot_unread_tok:,.0f} output tokens, ${tot_unread_usd:.2f}")
out.append("")
out.append("per file: reads / mentions / writes | out-tok written | name")
for fo in FOLD:
    for v in sorted([v for v in files.values() if v["fo"] == fo], key=lambda v: v["name"]):
        out.append(f"  {fo[:4]} r{v['reads']:2} m{v['mentions']:2} w{v['writes']:2} | {v['wtok']:7,.0f} | {v['name']}")
(EVID / "goal_78.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out[:14]))
