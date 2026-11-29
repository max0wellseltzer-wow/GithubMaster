"""goal_74: most repeated tool-call sequences in main sessions (last 14 days). Tool calls flattened in order per session, commands normalised
(paths, hashes, numbers, quoted strings -> placeholders; Bash keyed by first word(s) of up to 3 chained segments).
Sequences of 2-4 calls, counted in each session separately; sequences made of one repeated key (e.g. Read,Read) are skipped as noise,
and so are windows crossing a typed message of Max (a new turn of his). Tokens per run = non-cached tokens (input + cache writes + output) of the
requests that carry the run's calls, list $ = the same requests' full list cost (includes cache reads). Candidates for scripts are named by hand.
usage: python goal_74.py"""
import re, collections
from lean_common import *
seqs = sequences()
SUB = {"git": 1, "gh": 1, "python": 1, "python3": 1, "powershell.exe": 3, "py": 1, "npm": 1, "pip": 1}


def norm_cmd(c):
    c = re.sub(r"^\s*(cd\s+\S+\s*(&&|;)\s*)+", "", c.strip())
    segs = re.split(r"\s*(?:&&|\|\||;|\|)\s*", c)[:3]
    out = []
    for sg in segs:
        w = sg.split()
        if not w: continue
        k = w[0].split("/")[-1].split("\\")[-1].lower()
        if k.startswith("./"): k = k[2:]
        extra = ""
        if k in ("python", "python3", "py") and "-c" in w[1:2]:
            extra = "-c"
        elif k in ("python", "python3", "py"):
            sc = [x for x in w[1:] if not x.startswith("-")]
            extra = (sc[0].split("/")[-1].split("\\")[-1] if sc else "") + (" " + sc[1] if len(sc) > 1 and not re.search(r"[\\/.]", sc[1]) and len(sc[1]) < 14 else "")
        elif k in ("git", "gh"):
            sc = [x for x in w[1:] if not x.startswith("-")]
            if k == "git" and "-C" in w: sc = [x for x in w[w.index("-C") + 2:] if not x.startswith("-")]
            extra = " ".join(sc[:1] + (sc[1:2] if k == "gh" else []))
        elif k.startswith("powershell"):
            m = re.search(r"-File\s+(\S+)", sg); extra = (m.group(1).split("/")[-1].split("\\")[-1]) if m else "cmd"
        elif k in ("cat", "ls", "head", "tail", "grep", "rg", "sed", "wc", "echo", "find", "sleep", "test"):
            extra = ""
        out.append((k + " " + extra).strip())
    return "Bash:" + "|".join(out)


def key(name, inp):
    if name in ("Bash", "PowerShell"): return norm_cmd(inp.get("cmd") or "")
    if name == "Read":
        p = inp.get("p") or ""
        return "Read:" + (p.rsplit(".", 1)[-1].lower() if "." in p.rsplit("/", 1)[-1].rsplit("\\", 1)[-1] else "noext")
    if name in ("Edit", "Write"): return name
    return name


cnt = collections.Counter(); cost = collections.defaultdict(lambda: [0, 0.0])
total_calls = 0
for sid, ev in seqs.items():
    calls = []   # (key, event idx)
    for i, e in enumerate(ev):
        if e["k"] == "u": calls.append(None); continue     # turn boundary
        for name, inp in e["tools"]:
            calls.append((key(name, inp), i)); total_calls += 1
    for L in (2, 3, 4):
        for j in range(len(calls) - L + 1):
            w = calls[j:j + L]
            if any(x is None for x in w): continue
            ks = tuple(x[0] for x in w)
            if len(set(ks)) == 1: continue
            idxs = sorted(set(x[1] for x in w))
            cnt[ks] += 1
            c = cost[ks]; c[0] += sum(ev[i]["tok"] for i in idxs); c[1] += sum(ev[i]["usd"] for i in idxs)
# rank by count * length (calls saved if scripted)
ranked = sorted(cnt.items(), key=lambda kv: -(kv[1] * (len(kv[0]) - 1)))
out = [f"goal 74 repeated tool-call sequences (window 2026-10-18..2026-11-01; main sessions only; {total_calls} tool calls in {len(seqs)} sessions)",
       "rank by count x (calls-1). Overlapping windows are counted, so a 4-call chain also lists its 2- and 3-call parts: pick non-nested ones.", ""]
def sub(a, b):
    return len(a) < len(b) and any(b[i:i + len(a)] == a for i in range(len(b) - len(a) + 1))
def top(lst, n):
    res = []
    for k, c in lst:
        if any(sub(k, r) and c <= rc * 1.6 for r, rc in res): continue   # part of an already listed longer chain
        res.append((k, c))
        if len(res) == n: break
    return res
def line(k, n):
    t, u = cost[k]
    return f"{n:5}x  tokens/run {t/n:7.0f}  list$/run {u/n:.3f}  | " + " -> ".join(k)
out.append("A. top 10 of all sequences (non-nested):")
for k, n in top(ranked, 10): out.append(line(k, n))
bashy = [(k, n) for k, n in ranked if all(x.startswith("Bash:") for x in k)]
out.append("")
out.append("B. top 10 sequences made only of Bash/PowerShell calls (the scriptable kind):")
for k, n in top(bashy, 10): out.append(line(k, n))
mixed = [(k, n) for k, n in ranked if sum(x.startswith("Bash:") for x in k) >= 1 and not all(x.startswith("Bash:") for x in k)]
out.append("")
out.append("C. top 10 mixed sequences containing a Bash step:")
for k, n in top(mixed, 10): out.append(line(k, n))
out.append("")
out.append("HAND NOTES (judged by reading the lists above; nothing built):")
out.append("- could become a script: Write -> `gh issue comment` (30x, ~1,600 tokens/run): the post-change note on issue #41; one script taking the shas.")
out.append("- could become a script: Edit -> pytest/ruff chain (12-13x, 3,500-8,600 tokens/run): one check call that returns only failures (check.bat exists).")
out.append("- could become a script: Agent -> python -c reading batches2.json -> Agent (14-16x, ~5,000 tokens/run): a fan-out/collect runner.")
out.append("- could become a script: Bash grep -> Bash sed (5x each, 3,000-9,000 tokens/run, variants): one 'search then show slice' helper.")
out.append("- not scriptable: Read/Edit/Write/Grep editing chains (the whole of list A, 50-130x each): this is the work itself; only a cheaper model or smaller reads would help.")
out.append("Limits: Bash commands are normalised crudely (chained segments split on && ; |), so Bash variants split into many keys and undercount; no Bash-only sequence repeats more than 5x.")
open(EVID / "goal_74.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out[:45]))
