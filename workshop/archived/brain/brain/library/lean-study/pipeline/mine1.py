"""mine1.py: goals 68, 70, 74, 75, 77 from transcripts, streaming, small memory. Spend by kind of work, spend in sessions with no commit,
repeated reads inside and across sessions, repeated shell commands, repeated errors. usage: python mine1.py <out.txt> [since YYYY-MM-DD]
List-price estimates. Sessions are classed by words in Max's first typed prompts: a rough class, read it as rough."""
import collections, json, os, pathlib, re, sys, time, datetime
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
out = sys.argv[1]; since = sys.argv[2] if len(sys.argv) > 2 else "2026-10-24"
cut = datetime.datetime.strptime(since, "%Y-%m-%d").timestamp()
PRICE = {"opus-5": (4, 5, 8, .2, 20), "fable": (10, 12.5, 20, .25, 50), "sonnet": (2, 2.5, 4, .1, 10), "haiku": (1, 1.25, 2, .1, 5)}
def usd(model, u):
    p = next((v for k, v in PRICE.items() if k in (model or "")), PRICE["opus-5"])
    c = u.get("cache_creation") or {}
    w1 = c.get("ephemeral_1h_input_tokens", 0); w5 = c.get("ephemeral_5m_input_tokens", u.get("cache_creation_input_tokens", 0) - w1)
    return (u.get("input_tokens", 0) * p[0] + w5 * p[1] + w1 * p[2] + u.get("cache_read_input_tokens", 0) * p[3] + u.get("output_tokens", 0) * p[4]) / 1e6
KIND = [("token-study", r"token|usage|lean|context|cheap|cost|/clear|compact"), ("tooling", r"button|skill|handoff|atlas|mod\b|statusline|terminal|brain|hook|library"),]
def kind(text):
    t = text.lower()
    for k, pat in KIND:
        if re.search(pat, t):
            return k
    return "trading-build-other"
reads = collections.defaultdict(lambda: [0, 0, set()])  # path: count, chars, sessions
bash = collections.defaultdict(lambda: [0, 0])          # normalized command: count, result chars
errs = collections.defaultdict(lambda: [0, 0])          # normalized error: count, chars
spend = collections.Counter(); nocommit = collections.Counter(); sess_n = collections.Counter(); commits = collections.Counter()
within = [0, 0]; across = [0, 0]
def norm_cmd(c):
    c = re.sub(r"^\s*(cd\s+\S+\s*(&&|;)\s*)+", "", c.strip())
    w = re.split(r"\s+", c)[:3]
    return " ".join(re.sub(r"[\d]+", "#", x)[:24] for x in w if not x.startswith("/c/") and "\\" not in x)[:60]
def norm_err(s):
    return re.sub(r"\s+", " ", re.sub(r"[A-Za-z]:[\\/][^\s'\"]+|/c/[^\s'\"]+|\d+", "#", s))[:80]
files = []
for d in (pathlib.Path.home() / ".claude/projects").iterdir():
    if d.is_dir() and "Temp" not in d.name:
        for f in d.glob("*.jsonl"):
            if f.stat().st_mtime >= cut:
                files.append((f, d))
t0 = time.time()
for f, d in files:
    typed, sid, pend, seen_msg, seen_here = [], f.stem, {}, set(), {}
    total, did_commit = 0.0, False
    sub = list((d / f.stem / "subagents").glob("*.jsonl")) if (d / f.stem / "subagents").exists() else []
    for g in [f] + sub:
        with g.open(encoding="utf-8", errors="replace") as h:
            for line in h:
                if len(line) > 2_000_000 or ('"assistant"' not in line[:200] and '"user"' not in line[:200] and '"type":"assistant"' not in line and '"type":"user"' not in line):
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                m = e.get("message") or {}; c = m.get("content")
                if e.get("timestamp", "9") < since:
                    continue
                if e.get("type") == "assistant":
                    if m.get("id") in seen_msg:
                        pass
                    else:
                        seen_msg.add(m.get("id")); total += usd(m.get("model"), m.get("usage") or {})
                    for b in c if isinstance(c, list) else []:
                        if b.get("type") == "tool_use":
                            pend[b["id"]] = (b.get("name"), b.get("input") or {})
                            if b.get("name") == "Bash" and "git commit" in str((b.get("input") or {}).get("command")):
                                did_commit = True; commits[sid] += 1
                elif e.get("type") == "user":
                    if isinstance(c, str) and g == f and len(typed) < 3 and not c.lstrip().startswith("<"):
                        typed.append(c[:400])
                    for b in c if isinstance(c, list) else []:
                        if b.get("type") == "text" and g == f and len(typed) < 3 and not b.get("text", "").lstrip().startswith("<"):
                            typed.append(b.get("text", "")[:400])
                        if b.get("type") != "tool_result":
                            continue
                        name, inp = pend.pop(b.get("tool_use_id"), (None, {}))
                        s = b.get("content"); s = s if isinstance(s, str) else json.dumps(s)
                        if b.get("is_error"):
                            k = f"{name}: {norm_err(s)}"; errs[k][0] += 1; errs[k][1] += len(s)
                        elif name == "Read":
                            p = str(inp.get("file_path")).replace("\\", "/").lower()
                            key = (p, inp.get("offset"), inp.get("limit"))
                            r = reads[p]
                            if key in seen_here:
                                within[0] += 1; within[1] += len(s)
                            elif sid not in r[2] and r[2]:
                                across[0] += 1; across[1] += len(s)
                            seen_here[key] = 1; r[0] += 1; r[1] += len(s); r[2].add(sid)
                        elif name == "Bash":
                            k = norm_cmd(str(inp.get("command"))); bash[k][0] += 1; bash[k][1] += len(s)
    k = kind(" ".join(typed)); spend[k] += total; sess_n[k] += 1
    if not did_commit:
        nocommit[k] += total
    del pend, seen_msg, seen_here
w = open(out, "w", encoding="utf-8")
def P(*a):
    print(*a); print(*a, file=w)
P(f"since {since}, {len(files)} sessions, {time.time() - t0:.0f} s; list-price estimates; temp-folder test runs excluded")
T = sum(spend.values())
P(f"\nSPEND BY KIND OF WORK (rough class from first prompts) total ${T:,.0f}")
for k, v in spend.most_common():
    P(f"  {k:22} ${v:8,.0f} {v / T:5.1%}  sessions {sess_n[k]:4}  in sessions with no git commit ${nocommit[k]:,.0f}")
P(f"  sessions naming git commit: {len(commits)}, commits named {sum(commits.values())}, dollars per commit overall ${T / max(1, sum(commits.values())):.2f}")
P(f"\nRE-READS, exact same path and slice inside a session: {within[0]} reads, ~{within[1] // 4:,} tokens")
P(f"FIRST READ OF A FILE ANOTHER SESSION ALREADY READ: {across[0]} reads, ~{across[1] // 4:,} tokens (content may have changed)")
P("TOP FILES BY CHARS READ, sessions")
for p, r in sorted(reads.items(), key=lambda x: -x[1][1])[:15]:
    P(f"  ~{r[1] // 4:>9,} tok {r[0]:>4}x {len(r[2]):>3} sess {p[-70:]}")
P("\nTOP SHELL COMMANDS (first words), count, result tokens")
for k, r in sorted(bash.items(), key=lambda x: -x[1][0])[:25]:
    P(f"  {r[0]:>5}x ~{r[1] // 4:>9,} tok  {k}")
P("\nTOP ERRORS, count, tokens")
for k, r in sorted(errs.items(), key=lambda x: -x[1][0])[:25]:
    P(f"  {r[0]:>5}x ~{r[1] // 4:>8,} tok  {k}")
w.close()
