"""uptake: which Deck features real sessions actually use, from the transcripts and Deck's own logs.

census says where the turns go; uptake says which of Deck's parts took part. For each session (one transcript):
Deck's start text seen (brief, card, recall, protocol), deck MCP tools called, `deck ...` commands run in a shell,
the deck skill opened, and output the bank shortened. Brace verdicts come from DECK_HOME/lace/fired.jsonl.
Every feature that exists and was never used in the window is listed last: that list is the work.

    deck lace uptake [PATH...] [--days N] [--json]

Reads files only; calls nothing; standard library.
"""
import json
import os
import re
import time

NAME = "uptake"
ABOUT = "which Deck features real sessions used (start text, MCP tools, deck commands, braces, bank) and which never"

MARKS = {  # feature: text that only Deck puts in a session's context
    "brief": "DECK rev ",
    "card": "DECK CARD",
    "recall": "DECK memory",
    "instruction": "DECK instructs",
    "protocol": "PROTOCOL IN FORCE",
    "bank": "the same output as your run",
}
DECK_CMD = re.compile(r"(?:^|[\s;&|(\"'])(?:deck(?:\.exe)?|python3?\s+(?:-\w+\s+)*-m\s+deck)\s+([a-z][\w-]*)(?:\s+([a-z][\w-]*))?")
GROUPS = {"x", "lace", "q", "router", "memory", "lib", "graph", "bank", "packs", "vault"}  # counted with their 2nd word


HEAD_LINES = 120
BENCH = "Reply with only the word ok."  # bench/hw/tokcount.py's ASK: scripted claude -p runs, hooks off by design
PROBE = re.compile(r"[A-Za-z0-9 ,.:;()/_-]{40,}")


def _probe(text: str) -> str:
    """A stretch of the handoff that survives JSON escaping, to find it in a later transcript."""
    m = PROBE.search(" ".join(str(text or "").split()))
    return m.group(0)[:60].strip() if m else ""


def handoffs(by_sid: dict, days: float) -> dict:
    """Every handoff written in the window (task handoffs in Deck's state, rebirth handoffs in DECK_HOME/handoffs/),
    and whether a later session's start carried it: the proof that a handoff reached the next session."""
    from deck.base import core, store
    cut = time.time() - days * 86400 if days else 0
    rows = []
    st = store._read_json(store.path("state.json"), {}) or {}
    for task in (st.get("tasks") or {}).values() if isinstance(st.get("tasks"), dict) else st.get("tasks") or []:
        for h in (task.get("handoffs") or []) if isinstance(task, dict) else []:
            if core.utc_secs(h.get("t")) >= cut:
                rows.append((str(h.get("who") or ""), str(h.get("text") or ""), f"task {task.get('id', '?')}"))
    d = store.path("handoffs")
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        fp = os.path.join(d, n)
        try:
            if os.path.getmtime(fp) >= cut:
                with open(fp, encoding="utf-8", errors="replace") as f:
                    rows.append((n.rsplit(".", 1)[0], f.read(4000), "rebirth"))
        except OSError:
            continue
    out = {"written": len(rows), "reached": 0, "lost": []}
    for who, text, kind in rows:
        pr = _probe(text)
        hit = bool(pr) and any(pr in s["head"] for sid, s in by_sid.items() if not (who and sid.startswith(who[:8])))
        out["reached"] += hit
        if not hit:
            out["lost"].append(f"{kind}: {pr or text[:60]}")
    return out


def _sessions(paths, days):
    from deck.lace import census
    return census.find(paths, days)


def scan_file(path: str) -> dict:
    """One transcript -> what Deck did in it."""
    s = {"marks": {}, "mcp": {}, "cmds": {}, "skill": 0, "turns": 0, "tokens": 0, "head": ""}
    seen_msg = set()
    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return s
    with f:
        for n, ln in enumerate(f):
            if n < HEAD_LINES and len(s["head"]) < 200_000:  # the start text (brief, card, handoff) lands in the first lines
                s["head"] += ln[:20000]
            for k, m in MARKS.items():
                if m in ln:
                    s["marks"][k] = s["marks"].get(k, 0) + 1
            if '"tool_use"' not in ln and '"usage"' not in ln:
                continue
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            msg = rec.get("message") if isinstance(rec, dict) else None
            if not isinstance(msg, dict) or msg.get("role") != "assistant":
                continue
            mid = msg.get("id")
            if mid and mid not in seen_msg:
                seen_msg.add(mid)
                s["turns"] += 1
                u = msg.get("usage") or {}
                s["tokens"] += sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens",
                                                                 "cache_creation_input_tokens", "output_tokens"))
            for p in msg.get("content") if isinstance(msg.get("content"), list) else []:
                if not isinstance(p, dict) or p.get("type") != "tool_use":
                    continue
                name, inp = str(p.get("name") or ""), p.get("input") if isinstance(p.get("input"), dict) else {}
                if name.startswith("mcp__deck__"):
                    t = name[len("mcp__deck__"):]
                    if t == "deck_tool" and inp.get("name"):
                        t = "deck_tool:" + str(inp.get("name"))
                    s["mcp"][t] = s["mcp"].get(t, 0) + 1
                elif name == "Skill" and str(inp.get("skill") or "").split(":")[-1] == "deck":
                    s["skill"] += 1
                elif name in ("Bash", "PowerShell"):
                    for c, sub in DECK_CMD.findall(str(inp.get("command") or "")):
                        c = f"{c} {sub}" if c in GROUPS and sub else c
                        s["cmds"][c] = s["cmds"].get(c, 0) + 1
    return s


def _project(fp: str) -> str:
    """The folder a transcript belongs to, from Claude Code's projects/<folder-with-dashes>/ name: C--deck -> deck."""
    d = os.path.basename(os.path.dirname(fp))
    d2 = re.sub(r"^(?:[A-Za-z]--|-)", "", d)
    d2 = re.sub(r"^(?:Users|home)-[^-]+-?", "", d2)
    return d2.split("--")[-1].strip("-") or d


SCRATCH = re.compile(r"AppData-Local-Temp|(?:^|-)tmp-|runs-save-copies|scratchpad", re.I)


def _is_scratch(fp: str) -> bool:
    """A session run in a temp or copy folder (scripted bench and drill runs), not in a real project."""
    return bool(SCRATCH.search(os.path.basename(os.path.dirname(fp))))


def _is_sub(fp: str) -> bool:
    if "subagents" in fp.replace("\\", "/").split("/") or os.path.basename(fp).startswith("agent-"):
        return True
    try:
        with open(fp, encoding="utf-8", errors="replace") as f:
            return '"isSidechain":true' in f.readline().replace(" ", "")
    except OSError:
        return False


def fired(days: float) -> dict:
    """Brace verdicts in the window: {brace: {kind: n}}."""
    from deck.lace import path
    cut = time.time() - days * 86400 if days else 0
    out = {}
    try:
        with open(path("fired.jsonl"), encoding="utf-8", errors="replace") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if float(r.get("t") or r.get("time") or 0) < cut:
                    continue
                b = out.setdefault(str(r.get("brace")), {})
                k = str(r.get("kind"))
                b[k] = b.get(k, 0) + 1
    except OSError:
        pass
    return out


USED_BY = {"recall": ("deck_recall", "deck_brief", "recall", "brief", "now", "deck_now"),
           "note": ("deck_note", "note"), "handoff": ("deck_handoff", "handoff"),
           "find": ("x find", "x outline", "x show", "x map"), "run": ("deck_run", "run"),
           "log": ("deck_log", "log")}


def _rows(name: str, days: float) -> list:
    from deck.lace import path
    cut = time.time() - days * 86400 if days else 0
    out = []
    try:
        with open(path(name), encoding="utf-8", errors="replace") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict) and float(r.get("t") or 0) >= cut:
                    out.append(r)
    except OSError:
        pass
    return out


def offers(by_sid: dict, days: float) -> dict:
    """offer brace: {offer: [said, followed]}; followed = that session used the offered tool (any time)."""
    out = {}
    for r in _rows("offers.jsonl", days):
        key = str(r.get("offer") or "").split(":")[0]
        s = by_sid.get(str(r.get("sid") or ""))
        if s and s.get("scratch"):  # said in a temp or copy folder's scripted run
            continue
        row = out.setdefault(key, [0, 0])
        row[0] += 1
        if s and any(u in s["mcp"] or u in s["cmds"] for u in USED_BY.get(key, ())):
            row[1] += 1
    return out


def catalog() -> dict:
    """Everything that could have been used: MCP tools listed by default, the everyday commands, braces on."""
    from deck.base import jobs
    from deck import lace
    cmds = sorted({w for j in jobs.JOBS for w in j[4].split()})
    on = [b for b in lace.BRACES if lace.enabled(b)]
    return {"mcp": list(jobs.core_tools()), "cmds": cmds, "braces": on}


def report(paths=None, days: float = 14) -> dict:
    files = _sessions(paths, days)
    tot = {"sessions": len(files), "subagents": 0, "turns": 0, "tokens": 0, "with": {}, "mcp": {}, "cmds": {}, "skill_sessions": 0}
    by_sid = {}
    for fp in files:
        s = scan_file(fp)
        s["scratch"] = _is_scratch(fp)
        by_sid[os.path.basename(fp)[:-6]] = s
        if _is_sub(fp):  # a subagent's transcript: no SessionStart, so no start text by design
            tot["subagents"] += 1
            continue
        if BENCH in s["head"][:4000]:  # a measurement run (hooks and MCP off on purpose), not a working session
            tot["bench"] = tot.get("bench", 0) + 1
            continue
        if s["scratch"]:  # a temp or copy folder: scripted runs, counted apart so they do not dilute real work
            tot["scratch"] = tot.get("scratch", 0) + 1
            continue
        if not s["turns"] and not s["marks"]:  # no model turn and no start text: a stub (a cloud session leaves a
            tot["stubs"] = tot.get("stubs", 0) + 1  # pr-link line), not a session
            continue
        proj = tot.setdefault("projects", {}).setdefault(_project(fp), {"sessions": 0, "called": 0, "brief": 0})
        proj["sessions"] += 1
        proj["called"] += bool(s["mcp"] or s["cmds"] or s["skill"])
        proj["brief"] += "brief" in s["marks"]
        tot["turns"] += s["turns"]
        tot["tokens"] += s["tokens"]
        for k in s["marks"]:
            tot["with"][k] = tot["with"].get(k, 0) + 1
        for k, n in s["mcp"].items():
            tot["mcp"][k] = tot["mcp"].get(k, 0) + n
        for k, n in s["cmds"].items():
            tot["cmds"][k] = tot["cmds"].get(k, 0) + n
        if s["skill"]:
            tot["skill_sessions"] += 1
        if s["mcp"] or s["cmds"] or s["skill"]:
            tot["with"]["any_call"] = tot["with"].get("any_call", 0) + 1
    if not paths:  # cloud sessions leave no transcript here: they are counted by their own deck calls, apart from
        from deck.see import cloudcalls  # the transcript sessions (their start text cannot be seen, so they stay out of
        cloud = cloudcalls.sessions(days)  # the "start text seen" shares); their commands join "deck commands"
        tot["cloud"] = {"sessions": len(cloud), "calls": sum(sum(c["cmds"].values()) for c in cloud.values()),
                        "ran_brief": sum(1 for c in cloud.values() if "brief" in c["cmds"])}
        for c in cloud.values():
            for k, n in c["cmds"].items():
                tot["cmds"][k] = tot["cmds"].get(k, 0) + n
    tot["braces"] = fired(days)
    tot["offers"] = offers(by_sid, days)
    tot["handoffs"] = handoffs(by_sid, days)
    gaps = [r for r in _rows(os.path.join("..", "live_gaps.jsonl"), days)]
    tot["link_down_found"] = len(gaps)
    cat = catalog()
    used_mcp = {k.split(":")[0] for k in tot["mcp"]}
    tot["never"] = {"mcp": [t for t in cat["mcp"] if t not in used_mcp],
                    "cmds": [c for c in cat["cmds"] if not any(k.split()[0] == c for k in tot["cmds"])],
                    "braces": [b for b in cat["braces"] if b not in tot["braces"]]}
    tot["days"] = days
    return tot


def _pct(n: int, d: int) -> str:
    return f"{n}/{d} ({100 * n // d if d else 0}%)"


def text(r: dict) -> str:
    n = r["sessions"] - r.get("subagents", 0) - r.get("bench", 0) - r.get("stubs", 0) - r.get("scratch", 0)
    out = [f"uptake, last {r['days']:g} days: {n} sessions (not counted below: {r.get('subagents', 0)} subagent "
           f"transcripts, {r.get('bench', 0)} bench runs, {r.get('scratch', 0)} in temp or copy folders, {r.get('stubs', 0)} stubs with no model turn), "
           f"{r['turns']} model turns, {r['tokens']:,} tokens"]
    cl = r.get("cloud") or {}
    if cl.get("sessions"):
        out.append(f"cloud sessions (no transcript here; seen by their deck calls, not in the shares below): "
                   f"{cl['sessions']}, {cl['calls']} deck calls, ran deck brief: {cl['ran_brief']}/{cl['sessions']}")
    out.append("start text seen: " + ", ".join(f"{k} {_pct(r['with'].get(k, 0), n)}" for k in MARKS))
    out.append(f"called Deck at all: {_pct(r['with'].get('any_call', 0), n)}; deck skill opened: "
               f"{_pct(r['skill_sessions'], n)}")
    top = sorted(r["mcp"].items(), key=lambda x: -x[1])[:12]
    out.append("MCP tools: " + (", ".join(f"{k} {v}" for k, v in top) or "none"))
    top = sorted(r["cmds"].items(), key=lambda x: -x[1])[:15]
    out.append("deck commands: " + (", ".join(f"{k} {v}" for k, v in top) or "none"))
    br = sorted(((b, sum(k.values())) for b, k in r["braces"].items()), key=lambda x: -x[1])
    out.append("brace verdicts: " + (", ".join(f"{b} {v}" for b, v in br) or "none"))
    if r.get("offers"):
        out.append("offers said/followed: " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(r["offers"].items())))
    pr = sorted((r.get("projects") or {}).items(), key=lambda x: -x[1]["sessions"])
    if pr:
        out.append("per project (sessions, called Deck, brief seen): " + "; ".join(
            f"{k} {v['sessions']}/{v['called']}/{v['brief']}" for k, v in pr[:12]))
    h = r.get("handoffs") or {}
    out.append(f"handoffs written: {h.get('written', 0)}, reached a later session's start: {h.get('reached', 0)}"
               + (f"; not seen again: {'; '.join(h['lost'][:3])}" if h.get("lost") else ""))
    out.append(f"live link found down by the keeper: {r.get('link_down_found', 0)} times")
    nv = r["never"]
    out.append(f"never used: {len(nv['mcp'])} default MCP tools ({' '.join(nv['mcp'])})")
    out.append(f"never used: {len(nv['braces'])} braces that are on ({' '.join(nv['braces'])})")
    out.append(f"never used: {len(nv['cmds'])} of the job-map commands")
    return "\n".join(out)


def cli(args: list) -> int:
    from deck.lace import census
    return census.report_cli("uptake", args, report, text)
