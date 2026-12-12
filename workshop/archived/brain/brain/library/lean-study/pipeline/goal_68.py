"""Goal 68: dollars per landed commit. Method: time-segment attribution per session."""
import re, collections
from pathlib import Path
from ls_common import *
d = load()
BAD = re.compile(r"nothing to commit|no changes added|nothing added|\bfatal:|\berror:|hook error|blocked|aborting|not a git", re.I)
OKRX = re.compile(r"\[[\w./#-]+(?: \(root-commit\))? [0-9a-f]{7,}\]")
sess = collections.defaultdict(lambda: dict(main=None, subs=[], proj=None))
for s in d:
    p = Path(s["path"])
    sid = p.parent.parent.name if s["sub"] else p.stem
    if s["sub"]: sess[sid]["subs"].append(s)
    else: sess[sid]["main"] = s; sess[sid]["proj"] = s["proj"]
    sess[sid].setdefault("proj", s["proj"])
total = 0.0; nocommit = 0.0; ncommit_total = 0
by = collections.defaultdict(lambda: [0, 0.0])     # (project, model) -> commits, dollars
no_commit_sessions = 0; nc_by_proj = collections.defaultdict(float)
for sid, v in sess.items():
    m = v["main"]
    allreq = []
    if m:
        allreq += [("m", e) for e in reqs(m)]
    for sb in v["subs"]:
        allreq += [("s", e) for e in reqs(sb)]
    if not allreq: continue
    proj = (m or v["subs"][0])["proj"]
    allreq.sort(key=lambda x: x[1]["ts"])
    stot = sum(e["cost"] for _, e in allreq); total += stot
    commits = []
    if m:
        tools = {}
        for e in m["ev"]:
            if e["k"] == "req":
                for tid, nm, brief in e["tools"]:
                    if nm == "Bash" and re.search(r"\bgit(?:\s+-C\s+\S+)?\s+commit\b", brief): tools[tid] = e["ts"]
            elif e["k"] == "res" and e["id"] in tools and not e["err"] and (OKRX.search(e["text"]) or not BAD.search(e["text"])):
                commits.append(e["ts"])
    commits = sorted(c for c in commits if c >= SINCE)
    if not commits:
        nocommit += stot; nc_by_proj[proj] += stot; no_commit_sessions += 1; continue
    ncommit_total += len(commits)
    idx = 0; seg = []; last = 0
    # spend up to each commit, split among commits made at the same segment end
    bounds = commits
    segs = collections.defaultdict(list)
    tail = 0.0
    for who, e in allreq:
        i = next((k for k, c in enumerate(bounds) if e["ts"] <= c + 1), None)
        if i is None: tail += e["cost"]
        else: segs[i].append(e)
    nocommit += tail; nc_by_proj[proj] += tail
    for i, es in segs.items():
        mc = collections.Counter()
        for e in es: mc[e["model"]] += e["cost"]
        model = mc.most_common(1)[0][0].replace("claude-", "")
        by[(proj, model)][1] += sum(e["cost"] for e in es)
    # commits count per segment boundary: each commit gets a share of its own segment (segments may be empty)
    for i in range(len(bounds)):
        es = segs.get(i, [])
        mc = collections.Counter()
        for e in es: mc[e["model"]] += e["cost"]
        model = mc.most_common(1)[0][0].replace("claude-", "") if mc else "none"
        by[(proj, model)][0] += 1
        if not mc: by[(proj, model)]  # zero-cost segment
landed = sum(v[1] for v in by.values())
L = ["Goal 68. Window 14d. Dollars per landed commit.",
     "METHOD: per session (main + its subagents, by timestamp), commit = Bash tool_use containing 'git ... commit' whose result is not an error and either shows '[branch sha]' or (commit -q prints nothing) lacks: nothing to commit, fatal:, error:, hook error, blocked. A 'git commit' inside quoted text or a failed -q commit with no message can slip through. Spend since the previous commit (or session start) up to this commit is attributed to it, labelled by the model with most dollars in the segment. Spend after the last commit, and whole sessions with no commit, = no-commit spend.",
     "WEAKNESS: time segments mix unrelated work (a commit gets credit for exploration done for another); commits made from subagents, from background shells, via IDE or by other tools are not seen; only sessions whose main transcript is in the window are matched; push/PR landings are not required; one commit in a long session absorbs all earlier spend; cost split by model uses dominant model only.",
     "", f"total spend ${total:,.2f}; landed (attributed to a commit) ${landed:,.2f} ({100*landed/total:.1f}%); no-commit ${nocommit:,.2f} ({100*nocommit/total:.1f}%) of which {no_commit_sessions} whole sessions; commits seen={ncommit_total}",
     "", "%-45s %-14s %7s %10s %10s" % ("project", "model", "commits", "dollars", "$/commit")]
for (p, mdl), (n, usd) in sorted(by.items(), key=lambda kv: -kv[1][1]):
    L.append("%-45s %-14s %7d %10.2f %10s" % (p[:45], mdl, n, usd, f"{usd/n:.2f}" if n else "-"))
L += ["", "No-commit spend by project: " + "; ".join(f"{p[:40]}=${v:.2f}" for p, v in sorted(nc_by_proj.items(), key=lambda kv: -kv[1])[:8]),
      "Overall $/commit = %.2f (landed $ / commits)" % (landed / max(ncommit_total, 1))]
open("C:/Autotrade/brain/library/lean-study/evidence/goal_68.txt", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
