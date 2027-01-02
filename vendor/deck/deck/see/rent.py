"""Context rent, by source: which file, tool result, hook or message the session keeps paying for.

Every turn re-reads the whole context at the cache-read price, so a 20k-token tool result that entered at turn 3 and
is still there at turn 40 cost 37 re-reads. rent = tokens x turns it was carried. This reads only the transcript
(no model, no tokens) and names the biggest payers, so Max sees why a session bloated and what a fresh start drops.
Tokens are estimated as characters / the ratio deck calib gives (4 until a fit on logged usage beats it).

Also counted: wasted repeats (an identical tool result over 500 characters, or the same Read slice of a file that was
not edited since: autotrade tools/context_rent.py), and the startup load: what the first turn already carried before
any work (CLAUDE.md files, SessionStart hook output, and the rest: system prompt, tools, MCP and the skills listing),
which every later turn re-reads too (GithubMaster budget.bill: price the load, not only the talk).
"""
import glob
import hashlib
import json
import os


def find(arg: str) -> str:
    """A transcript path, or the newest transcript whose session id starts with arg."""
    if arg and os.path.isfile(arg):
        return arg
    base = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "projects")
    hits = glob.glob(os.path.join(glob.escape(base), "*", (arg or "") + "*.jsonl"))
    return max(hits, key=os.path.getmtime) if hits else ""


def _text(c) -> str:
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(_text(x.get("text") or x.get("content") or "") if isinstance(x, dict) else str(x) for x in c)
    return ""


def sources(path: str) -> dict:
    """{source: [tokens, turn it entered]}, the number of turns, the last and first context sizes, what was carried
    before the first turn, and the wasted repeats."""
    names, srcs, turn, last, seen = {}, {}, 0, 0, set()
    first, pre, waste, inputs, hashes, reads, writes = 0, {}, {}, {}, set(), {}, {}
    from deck import calib
    cpt = calib.ratio()[0]
    steps, since = [], [0, False]  # [chars that entered since the last turn, a compaction in between]

    def put(key, chars):
        if chars > 0:
            since[0] += chars
            got = srcs.setdefault(key, [0, turn])
            got[0] += int(chars / cpt)
            if not turn:
                pre[key] = pre.get(key, 0) + int(chars / cpt)

    def wasted(kind, chars):
        w = waste.setdefault(kind, [0, 0])
        w[0] += int(chars / cpt)
        w[1] += 1

    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return {"src": {}, "turns": 0, "ctx": 0, "first": 0, "pre": {}, "waste": {}}
    with f:
        for ln in f:
            try:
                m = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(m, dict):
                continue
            if m.get("type") == "summary" or m.get("isCompactSummary"):
                srcs.clear()
                since[1] = True
                put("compaction summary", len(_text((m.get("message") or {}).get("content")) or m.get("summary") or ""))
                continue
            msg = m.get("message") or {}
            if m.get("type") == "assistant" and isinstance(msg, dict):
                u, mid = msg.get("usage"), msg.get("id")
                if isinstance(u, dict) and mid not in seen:
                    seen.add(mid)
                    turn += 1
                    now = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                            "cache_read_input_tokens"))
                    if turn > 1 and not since[1]:
                        steps.append([since[0], now - last])  # chars in, and the exact tokens the context grew by
                    since[0], since[1] = 0, False
                    last = now
                    first = first or last
                for p in msg.get("content") or []:
                    if isinstance(p, dict) and p.get("type") == "tool_use":
                        inp = p.get("input") or {}
                        what = inp.get("file_path") or inp.get("command") or inp.get("pattern") or inp.get("url") or ""
                        names[p.get("id")] = f"{p.get('name')}: {str(what)[:70]}"
                        inputs[p.get("id")] = (p.get("name"), inp)
                        if p.get("name") in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                            fp = str(inp.get("file_path") or inp.get("notebook_path") or "")
                            writes[fp] = writes.get(fp, 0) + 1
                        put("Claude's tool calls", len(json.dumps(inp)))
                    elif isinstance(p, dict) and p.get("type") in ("text", "thinking"):
                        put("Claude's own words", len(p.get("text") or p.get("thinking") or ""))
            elif m.get("type") == "user" and isinstance(msg, dict):
                c = msg.get("content")
                if isinstance(c, str):
                    put("hooks and reminders" if c.lstrip().startswith("<") else "The user's prompts", len(c))
                for p in c if isinstance(c, list) else []:
                    if isinstance(p, dict) and p.get("type") == "tool_result":
                        body = _text(p.get("content"))
                        put(names.get(p.get("tool_use_id"), "tool result"), len(body))
                        h = hashlib.sha1(body.encode("utf-8", "replace")).digest()
                        tool, inp = inputs.get(p.get("tool_use_id"), ("", {}))
                        slice_again = False
                        if tool == "Read":
                            fp = str(inp.get("file_path") or "")
                            k = (fp, inp.get("offset"), inp.get("limit"))
                            slice_again = k in reads and reads[k] == writes.get(fp, 0)
                            if slice_again:
                                wasted("same Read slice, file not edited since", len(body))
                            reads[k] = writes.get(fp, 0)
                        if len(body) > 500 and h in hashes and not slice_again:  # one repeat, counted once
                            wasted("identical tool result", len(body))
                        hashes.add(h)
                    elif isinstance(p, dict) and p.get("type") == "text":
                        t = p.get("text") or ""
                        put("hooks and reminders" if "<system-reminder>" in t else "The user's prompts", len(t))
            elif m.get("type") == "attachment":
                a = m.get("attachment") or {}
                put(f"hook: {a.get('hookName') or a.get('type') or 'attachment'}", len(json.dumps(a)))
    return {"src": srcs, "turns": turn, "ctx": last, "first": first, "pre": pre, "waste": waste, "steps": steps}


def calibration(steps: list) -> dict:
    """characters / 4 checked against the tokens the transcript logged exactly. Each step is one gap between two turns:
    the characters that entered the context, and how many tokens the context really grew by (from the usage the API
    returned). Fitted characters per token = sum of characters / sum of growth, on the even steps; then both rules
    predict the odd steps' growth from their characters, and the error is the sum of misses over the sum of growth.
    Steps where the context shrank (a cleared tool result) or nothing entered are left out and counted.
    What this cannot see (system reminders not written to the transcript, thinking dropped from later turns) lands
    in the fitted ratio, so the held-out error, not the ratio, says whether the fit helps."""
    good = [(c, g) for c, g in steps if c > 0 and g > 0]
    out = {"steps": len(steps), "used": len(good), "left_out": len(steps) - len(good)}
    if len(good) < 4:
        return dict(out, chars_per_token=None, note="fewer than 4 usable steps")
    fit, test = good[0::2], good[1::2]
    cpt = sum(c for c, _ in fit) / sum(g for _, g in fit)
    truth = sum(g for _, g in test)
    err4 = sum(abs(c / 4 - g) for c, g in test) / truth
    errf = sum(abs(c / cpt - g) for c, g in test) / truth
    whole = sum(c for c, _ in good) / sum(g for _, g in good)
    return dict(out, chars_per_token=round(whole, 3), fit_on_even=round(cpt, 3), err_div4=round(err4, 4),
                err_fitted=round(errf, 4), held_out=len(test), total_div4=round(sum(c for c, _ in test) / 4 / truth, 4),
                total_fitted=round(sum(c for c, _ in test) / cpt / truth, 4))


def session_cwd(path: str) -> str:
    """The folder the session ran in, from its transcript (deck rent may run anywhere)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for _, ln in zip(range(200), f):
                if '"cwd"' in ln:
                    try:
                        c = json.loads(ln).get("cwd")
                    except (ValueError, AttributeError):
                        continue
                    if c:
                        return str(c)
    except OSError:
        pass
    return ""


def memory_files(cwd: str) -> dict:
    """The CLAUDE.md files a session in cwd loads at start: the user's, then each folder from the root down."""
    from deck import calib
    out, d = {}, os.path.abspath(cwd) if cwd else ""
    user = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "CLAUDE.md")
    paths = [user]
    while d:
        paths += [os.path.join(d, "CLAUDE.md"), os.path.join(d, ".claude", "CLAUDE.md"), os.path.join(d, "CLAUDE.local.md")]
        up = os.path.dirname(d)
        d = "" if up == d else up
    for p in paths:
        try:
            out[p] = calib.tokens(os.path.getsize(p))
        except OSError:
            pass
    return out


def startup(s: dict, cwd: str = "") -> dict:
    """The load the first turn carried before any work, by source, and its rent over the session."""
    rows = {k: v for k, v in s["pre"].items() if k != "The user's prompts"}
    disk = {f"CLAUDE.md: {p}": n for p, n in memory_files(cwd).items()}
    room = max(s["first"] - sum(rows.values()) - s["pre"].get("The user's prompts", 0), 0) if s["first"] else sum(disk.values())
    if sum(disk.values()) > room:  # never more than the first turn carried (a CLAUDE.md seen in the transcript too)
        f = room / (sum(disk.values()) or 1)
        disk = {k: int(v * f) for k, v in disk.items()}
    rows.update({k: v for k, v in disk.items() if v})
    seen = sum(rows.values()) + s["pre"].get("The user's prompts", 0)
    if s["first"] > seen:
        rows["system prompt, tools, MCP, skills listing (not in the transcript)"] = s["first"] - seen
    total = sum(rows.values())
    if s["first"] and total > s["first"]:  # the estimate overshot: the first turn's real size is the ceiling
        f = s["first"] / total
        rows = {k: int(v * f) for k, v in rows.items()}
        total = sum(rows.values())
    return {"tokens": total, "rent": total * max(s["turns"] - 1, 0),
            "rows": [{"source": k, "tokens": v} for k, v in sorted(rows.items(), key=lambda kv: -kv[1])]}


def bill(path: str, top: int = 12, cwd: str = "") -> dict:
    s = sources(path)
    rows = sorted(((k, tok, max(s["turns"] - t0, 0)) for k, (tok, t0) in s["src"].items()),
                  key=lambda r: -r[1] * max(r[2], 1))
    total = sum(r[1] for r in rows) or 1
    return {"turns": s["turns"], "ctx": s["ctx"], "carried": total,
            "rows": [{"source": k, "tokens": tok, "turns": n, "rent": tok * n, "share": round(100 * tok / total)}
                     for k, tok, n in rows[:top]],
            "startup": startup(s, cwd), "calibration": calibration(s.get("steps") or []),
            "waste": [{"kind": k, "tokens": v[0], "times": v[1]} for k, v in sorted(s["waste"].items(), key=lambda kv: -kv[1][0])]}


def text(b: dict) -> str:
    out = [f"context {b['ctx'] // 1000}k after {b['turns']} turns; ~{b['carried'] // 1000}k tokens carried. "
           "Biggest rent (tokens x turns carried, each turn re-reads them):"]
    for r in b["rows"]:
        out.append(f" {r['rent'] // 1000:>7}k  {r['tokens'] // 1000:>4}k x {r['turns']:>3}  {r['share']:>3}%  {r['source']}")
    st = b.get("startup") or {}
    if st.get("tokens"):
        out.append(f"startup load: ~{st['tokens'] // 1000}k tokens before any work, re-read by every turn "
                   f"(~{st['rent'] // 1000}k rent):")
        out += [f" {r['tokens'] // 1000:>7}k  {r['source']}" for r in st["rows"][:6]]
    for w in b.get("waste") or []:
        out.append(f"wasted: {w['kind']}: {w['times']}x, ~{w['tokens'] // 1000}k tokens")
    c = b.get("calibration") or {}
    if c.get("chars_per_token"):
        out.append(f"characters / 4 against this transcript's logged tokens: {c['chars_per_token']} characters per token "
                   f"over {c['used']} turn gaps; on {c['held_out']} held-out gaps the summed growth reads "
                   f"x{c['total_div4']} by /4 and x{c['total_fitted']} by the fit (1 = exact), "
                   f"per-gap miss {c['err_div4'] * 100:.0f}% vs {c['err_fitted'] * 100:.0f}%")
    return "\n".join(out)


def top_line(b: dict) -> str:
    """One line for Max when a session bloats: what the rent mostly is."""
    if not b.get("rows"):
        return ""
    r = b["rows"][0]
    return f"biggest rent: {r['source']} ({r['tokens'] // 1000}k x {r['turns']} turns)"
