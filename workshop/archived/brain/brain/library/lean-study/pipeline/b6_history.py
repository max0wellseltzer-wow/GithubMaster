"""b6_history.py: deep cut of the transcripts: what fills a restart, real re-learning after handoffs, costliest shell commands, the output cap's record,
Write rewrites by similarity, needless re-reads, injected text by source, skills loaded. Reads only."""
import difflib, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, r"C:\Autotrade\tools")
from cost_truth import ROOT, TS, finish, scan_file
since = TS("2026-10-24T00:00:00+00:00")
restart = defaultdict(int)
nrestart = 0
hand, plain = [], []
shell = Counter()
shelln = Counter()
cap_cut = cap_tok = nocap = outreads = 0
writes = defaultdict(list)
read_after_write = rab_tok = 0
same_path = sp_tok = 0
inject = Counter()
injectn = Counter()
skills = Counter()
tooltok = Counter()
HANDOFF = re.compile(r"[Hh]andoff|brain/handoffs|Exact next step")
for f in ROOT.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    sub = "subagents" in str(f)
    reps = scan_file(f, since, 1e12)
    if not reps:
        continue
    finish(reps, sub)
    if not sub:
        for i, r in enumerate(reps):
            if i and r.first:
                nrestart += 1
                for it in r.items:
                    restart[it[0]] += it[1] // 4
    names, first_user, seen_read, wrote = {}, None, {}, {}
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            msg = row.get("message") or {}
            c = msg.get("content")
            if row.get("type") == "attachment":
                a = row.get("attachment") or {}
                if a.get("type", "").startswith("hook"):
                    k = str(a.get("hookEvent") or "") + ":" + re.sub(r"[^A-Za-z_ ]", "", str(a.get("content") or a.get("stdout") or ""))[:26]
                    inject[k] += len(line) // 4
                    injectn[k] += 1
                if a.get("type") == "invoked_skills":
                    for s in re.findall(r'"name":\s*"([\w:-]+)"', line)[:6]:
                        skills[s] += 1
            if not isinstance(c, list):
                if row.get("type") == "user" and first_user is None and isinstance(c, str):
                    first_user = c[:1500]
                continue
            for b in c:
                if not isinstance(b, dict):
                    continue
                if b.get("type") == "text" and row.get("type") == "user" and first_user is None:
                    first_user = (b.get("text") or "")[:1500]
                if b.get("type") == "tool_use":
                    inp = b.get("input") or {}
                    n = b.get("name")
                    names[b.get("id")] = (n, inp)
                    if n == "Write" and not sub:
                        writes[(f.stem, inp.get("file_path"))].append(inp.get("content") or "")
                        wrote[inp.get("file_path")] = True
                    if n in ("Bash", "PowerShell") and "NOCAP" in (inp.get("command") or ""):
                        nocap += 1
                    if n == "Read" and "max-buttons/out/" in str(inp.get("file_path")).replace("\\", "/"):
                        outreads += 1
                if b.get("type") == "tool_result":
                    n, inp = names.get(b.get("tool_use_id"), ("?", {}))
                    body = b.get("content")
                    txt = body if isinstance(body, str) else json.dumps(body)
                    tok = len(txt) // 4
                    tooltok[n] += tok
                    if n in ("Bash", "PowerShell"):
                        cmd = (inp.get("command") or "").strip()
                        cmd = re.sub(r"^(cd\s+\S+\s*(&&|;)\s*|[A-Z_]+=\S*\s+)+", "", cmd)
                        key = " ".join(cmd.split()[:2])[:26]
                        key = re.sub(r"[\"'].*", "", key)
                        shell[key] += tok
                        shelln[key] += 1
                        if "max-buttons" in txt and " cut " in txt:
                            cap_cut += 1
                            m = re.search(r"cut \d+ of \d+ lines \(~([\d.]+)(k?) tokens", txt)
                            if m:
                                cap_tok += float(m.group(1)) * (1000 if m.group(2) else 1)
                    if n == "Read":
                        p = inp.get("file_path")
                        if p in wrote:
                            read_after_write += 1
                            rab_tok += tok
                        if p in seen_read:
                            same_path += 1
                            sp_tok += tok
                        seen_read[p] = 1
                    if n in ("Edit", "Write"):
                        seen_read.pop(inp.get("file_path"), None)
    if not sub and len(reps) >= 11 and first_user is not None:
        rec = (reps[0].ctx, reps[4].ctx, reps[9].ctx, (reps[9].ctx - reps[0].ctx) / 9)
        (hand if HANDOFF.search(first_user) else plain).append(rec)
def med(v, i):
    x = sorted(r[i] for r in v)
    return int(x[len(x) // 2]) if x else 0
print(f"A. RE-LEARNING: main sessions with 11+ replies. Started from a handoff note: n={len(hand)}; others: n={len(plain)}")
print(f"  context at replies 1, 5, 10 and growth a reply. handoff: {med(hand,0)} {med(hand,1)} {med(hand,2)} {med(hand,3)}   others: {med(plain,0)} {med(plain,1)} {med(plain,2)} {med(plain,3)}")
print(f"B. WHAT FILLS A RESTART ({nrestart} restarts; estimated tokens a restart, by chars/4)")
for k, v in sorted(restart.items(), key=lambda x: -x[1])[:9]:
    print(f"  {k:28} {v//max(nrestart,1):7}")
print("C. COSTLIEST SHELL COMMANDS (estimated tokens entering context)")
tot = sum(shell.values())
for k, v in shell.most_common(14):
    print(f"  {k:28} {v/1e6:6.2f}M {100*v/tot:5.1f}%  n {shelln[k]:5}  avg {v//max(shelln[k],1):6}")
print(f"D. OUTPUT CAP: outputs cut {cap_cut}, tokens it says it cut {int(cap_tok)}; follow-ups: NOCAP commands {nocap}, reads of saved output {outreads}")
pairs = same = 0
sim_chars = tot_chars = 0
for k, v in writes.items():
    for a, b in zip(v, v[1:]):
        if len(b) > 200000 or len(a) > 200000:
            continue
        pairs += 1
        tot_chars += len(b)
        la, lb = a.splitlines(), b.splitlines()
        r = difflib.SequenceMatcher(None, la, lb, autojunk=False).quick_ratio() if len(la) + len(lb) < 4000 else 0
        if r > .7:
            same += 1
            sim_chars += len(b)
print(f"E. WRITE REWRITES in main sessions: {pairs}; at least 70% same lines: {same} ({sim_chars/1e6:.2f}M of {tot_chars/1e6:.2f}M chars)")
print(f"F. READS: read back a file this session wrote: {read_after_write}, {rab_tok/1e6:.2f}M tok; same path read again with no edit between (any range): {same_path}, {sp_tok/1e6:.2f}M tok")
print("G. HOOK TEXT INJECTED (estimated tokens)")
for k, v in inject.most_common(10):
    print(f"  {k[:46]:48} {v/1e3:8.0f}k  n {injectn[k]:5}")
print("H. SKILLS RE-INJECTED after compaction:", skills.most_common(8))
print("I. ALL TOOL RESULTS by tool (M tok est):", [(k, round(v / 1e6, 2)) for k, v in tooltok.most_common(9)])
