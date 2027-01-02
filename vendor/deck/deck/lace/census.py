"""census: counts where a session's model turns go, so every other brace can be weighed in turns and dollars.

It removes no model work by itself. It is the meter: without it a brace can only count its own refusals, and a
self-count is not a measurement. rtk claimed 99.8% savings by its own counter while JetBrains measured +7.6% cost
on real runs (https://blog.jetbrains.com/ai/2026/07/rtk-claude-code-token-savings/). Under prompt caching the number
of model turns explains most of the cost (TurnCost, arXiv 2610.15093: 84% of variance), so the census counts turns
and what each one re-read, not bytes.

It reads Claude Code transcripts (JSONL), puts each model turn that called a tool in one class (orient, clerk,
retry, recheck, poll, check, edit, read, other), prices them at list prices, measures how predictable each turn was
from the turn before ("wits": a bigram model over common.shape()), and sets the lace's own fired.jsonl beside it.

CLI only, no hook handlers: `deck lace census [TRANSCRIPT_OR_DIR ...] [--json] [--days N]`.
Escape: nothing to escape; it only reads. Risk: the classes are heuristics on the call text (a check that writes
files, or a poll with a changing argument, lands in another class), and the prices are list prices, not a bill.
"""
import difflib
import json
import math
import os
import re
import time

from . import common

NAME = "census"
ABOUT = "where the model turns go: each turn classed, its re-read context priced, and how predictable it was"

CLASSES = ["orient", "clerk", "retry", "recheck", "poll", "check", "edit", "read",
           "run", "git", "agent", "mcp", "shell", "plan", "other"]
# A turn with several calls takes its most necessary call's class: it counts as waste only if every call was waste.
NEED = ["edit", "check", "run", "git", "agent", "mcp", "read", "orient", "shell", "plan", "other",
        "recheck", "retry", "poll", "clerk"]
# What used to fall in "other", named: a git move, a program run that is not a check, a subagent, a connector call,
# a file-moving shell line, the model's own bookkeeping tools. What is left in "other" is listed by `other_top`.
GIT_CMD = re.compile(r"^git\s+(?:add|commit|push|pull|fetch|merge|checkout|switch|rebase|stash|reset|restore|tag|"
                     r"cherry-pick|rm|mv|worktree|clone|remote|config|init|am|apply|revert|clean)\b|^gh\s")
RUN_CMD = re.compile(r"^(?:\S*python[\d.]*(?:\.exe)?|py|node|npm|npx|pnpm|yarn|pip[\d.]*|uv|cargo|go|make|cmake|"
                     r"docker|bash|sh|pwsh|powershell|deno|bun|java|dotnet|ruby|curl|wget|\./\S+|\S+\.(?:py|sh|ps1))\b")
SHELL_CMD = re.compile(r"^(?:mkdir|cp|mv|rm|touch|chmod|chown|ln|echo|printf|tar|unzip|zip|sleep|kill|pkill|export|"
                       r"source|cd|set|true|which|env|date|tee|sort|uniq|awk|sed\s+-i|jq|xargs|diff|patch)\b")
AGENT_TOOLS = ("Task", "Agent", "SendMessage", "TaskOutput")
PLAN_TOOLS = ("TodoWrite", "TodoRead", "ToolSearch", "Skill", "ExitPlanMode", "EnterPlanMode", "AskUserQuestion",
              "TaskCreate", "TaskUpdate", "TaskList", "TaskGet", "TaskStop")
EDITS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
READ_TOOLS = ("Read", "Grep", "Glob", "LS", "NotebookRead", "WebFetch", "WebSearch")
READ_CMDS = re.compile(r"^(?:ls|cat|find|head|tail|grep|egrep|rg|tree|wc|pwd|less|more|file|stat|du|"
                       r"sed(?!\s+-i)|git\s+(?:status|log|diff|show|ls-files|grep|blame|branch))\b")
ORIENT_CMDS = re.compile(r"^(?:ls|cat|find|tree|pwd)\b")
CLERK_CMD = re.compile(r"(?:^|[\s;&|(])deck(?:\.exe)?\s+(?:log|note|handoff|step-done|name|step)\b")
# List prices per million tokens, Opus 5.5 (input $4; cache read 0.05x; cache write 1.25x; output $20).
PRICES = {"input": 4.0, "cache_read": 0.20, "cache_write": 5.0, "output": 20.0}
TARGET_HINT = {"orient": "hand the session a map at start (no re-discovery)",
               "clerk": "do the bookkeeping in hooks, not as model calls",
               "retry": "answer a failure with its fix or a stored hint",
               "recheck": "answer an unchanged check from memory (res_judicata)",
               "poll": "wait in code and wake the model once",
               "check": "run checks in hooks; tell the model only a change",
               "read": "pre-load the files the step needs",
               "run": "a string Deck runs (deck run NAME), its output cut to the lines that matter",
               "git": "routine git moves as strings or hooks (commit, push, branch) with no model turn",
               "agent": "subagents on the cheapest model that fits; their reports cut short",
               "mcp": "batch connector calls; cache their answers (cells, deck q)",
               "shell": "file moves and setup as one script or string, not a turn each",
               "plan": "steps and todos kept by Deck (flows, clerk), not by model calls",
               "other": "look at the calls by hand (census other_top lists them)",
               "edit": "edits are the work itself"}


# ---------------- reading transcripts ----------------

def _num(u: dict, k: str) -> int:
    try:
        return int(u.get(k) or 0)
    except (TypeError, ValueError):
        return 0


def turns_of(records) -> list:
    """Raw transcript records (dicts) -> model turns, in order. A streamed message repeats its id on several lines
    (one per content block, same usage): those lines are one turn. Each turn: {"id", "calls", "usage"}; each call:
    {"name", "input", "id", "error"} with error filled from the matching tool_result in a later user message."""
    turns, by_id, calls_by_id, errors = [], {}, {}, {}
    for n, m in enumerate(records):
        if not isinstance(m, dict):
            continue
        msg = m.get("message")
        if not isinstance(msg, dict):
            continue
        content = msg.get("content")
        if m.get("type") == "assistant" or (m.get("type") is None and msg.get("role") == "assistant"):
            mid = msg.get("id") or m.get("uuid") or f"line{n}"
            t = by_id.get(mid)
            if t is None:
                t = by_id[mid] = {"id": mid, "calls": [], "usage": {}}
                turns.append(t)
            u = msg.get("usage")
            if isinstance(u, dict):
                for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"):
                    t["usage"][k] = max(t["usage"].get(k, 0), _num(u, k))
            for p in content if isinstance(content, list) else []:
                if isinstance(p, dict) and p.get("type") == "tool_use":
                    cid = str(p.get("id") or "")
                    if cid and cid in calls_by_id:
                        continue
                    inp = p.get("input")
                    c = {"name": str(p.get("name") or ""), "input": inp if isinstance(inp, dict) else {},
                         "id": cid, "error": False}
                    t["calls"].append(c)
                    if cid:
                        calls_by_id[cid] = c
        elif m.get("type") == "user" or msg.get("role") == "user":
            for p in content if isinstance(content, list) else []:
                if isinstance(p, dict) and p.get("type") == "tool_result":
                    body = p.get("content")
                    err = bool(p.get("is_error")) or (isinstance(body, str) and "<tool_use_error>" in body[:200])
                    errors[str(p.get("tool_use_id") or "")] = err
    for cid, err in errors.items():
        if cid in calls_by_id:
            calls_by_id[cid]["error"] = err
    return turns


def read_file(path: str) -> list:
    """One transcript file -> its turns. Bad lines are skipped."""
    recs = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for ln in f:
                if '"message"' not in ln:
                    continue
                try:
                    recs.append(json.loads(ln))
                except ValueError:
                    continue
    except OSError:
        return []
    return turns_of(recs)


def default_dir() -> str:
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    return os.path.join(base, "projects")


def find(paths=None, days: float = 14) -> list:
    """Transcript files: each path given (a file is always read; a folder is searched for *.jsonl modified within
    `days`), or the default projects folder."""
    cut = time.time() - days * 86400 if days and days > 0 else 0
    out = []
    for p in (paths or [default_dir()]):
        p = os.path.expanduser(p)
        if os.path.isfile(p):
            out.append(p)
            continue
        for d, _, names in os.walk(p):
            for n in names:
                fp = os.path.join(d, n)
                try:
                    if n.endswith(".jsonl") and os.path.getmtime(fp) >= cut:
                        out.append(fp)
                except OSError:
                    continue
    return sorted(set(out))


# ---------------- classes ----------------

def _cmd(c: dict) -> str:
    if c["name"] not in ("Bash", "PowerShell"):
        return ""
    _, rest = common.strip_cd(str(c["input"].get("command") or ""))
    return " ".join(rest.split())


def _similar(a: dict, b: dict) -> bool:
    x = json.dumps(a, sort_keys=True, default=str)[:2000]
    y = json.dumps(b, sort_keys=True, default=str)[:2000]
    if x == y:
        return True
    sm = difflib.SequenceMatcher(None, x, y)
    return sm.quick_ratio() >= 0.6 and sm.ratio() >= 0.6


def _is_edit(c: dict) -> bool:
    return c["name"] in EDITS


def _changes_files(c: dict) -> bool:
    cmd = _cmd(c)
    return _is_edit(c) or bool(cmd and common.WRITES.search(cmd))


def _classify_calls(calls: list) -> list:
    """One class per call, in order, for one session's calls."""
    out, last_check, cmds = [], {}, []
    edited, last_change = False, -1
    for i, c in enumerate(calls):
        name, cmd = c["name"], _cmd(c)
        core = common.check_core(str(c["input"].get("command") or "")) if cmd else ""
        prev = calls[i - 1] if i else None
        if name.startswith("mcp__deck__") or (cmd and CLERK_CMD.search(" " + cmd)):
            k = "clerk"
        elif prev and prev["error"] and prev["name"] == name and _similar(prev["input"], c["input"]):
            k = "retry"
        elif core and core in last_check and last_check[core] > last_change:
            k = "recheck"
        elif core:
            k = "check"
        elif cmd and not common.WRITES.search(cmd) and cmd in cmds[-3:]:
            k = "poll"
        elif _is_edit(c):
            k = "edit"
        elif not edited and (name in ("Read", "Grep", "Glob", "LS") or (cmd and ORIENT_CMDS.match(cmd))
                             or (cmd and READ_CMDS.match(cmd) and not common.WRITES.search(cmd))):
            k = "orient"
        elif name in READ_TOOLS or (cmd and READ_CMDS.match(cmd) and not common.WRITES.search(cmd)):
            k = "read"
        else:
            k = other_kind(c, cmd)
        out.append(k)
        if core:
            last_check[core] = i
        if _changes_files(c):
            last_change = i
        if _is_edit(c):
            edited = True
        cmds.append(cmd if cmd else None)
    return out


def other_kind(c: dict, cmd: str) -> str:
    """The named kind of a call that is not a check, edit or read."""
    name = c["name"]
    if name in AGENT_TOOLS:
        return "agent"
    if name in PLAN_TOOLS:
        return "plan"
    if name.startswith("mcp__"):
        return "mcp"
    if cmd:
        if GIT_CMD.match(cmd):
            return "git"
        if RUN_CMD.match(cmd):
            return "run"
        if SHELL_CMD.match(cmd):
            return "shell"
    return "other"


def other_head(c: dict) -> str:
    """What an unnamed call was, for other_top: the tool name, or a Bash line's first word."""
    cmd = _cmd(c)
    return f"{c['name']}: {cmd.split()[0][:30]}" if cmd else c["name"]


def classify_turns(turns: list) -> list:
    """One class per turn, aligned with `turns`; "talk" for a turn with no tool call."""
    calls = [c for t in turns for c in t["calls"]]
    per = iter(_classify_calls(calls))
    out = []
    for t in turns:
        ks = [next(per) for _ in t["calls"]]
        out.append(min(ks, key=NEED.index) if ks else "talk")
    return out


def classify(events) -> list:
    """The class of every model turn that called a tool, in order. `events`: raw transcript records (dicts as read
    from the JSONL) or turns from turns_of()."""
    ev = list(events)
    turns = ev if ev and all(isinstance(e, dict) and "calls" in e for e in ev) else turns_of(ev)
    return [k for k in classify_turns(turns) if k != "talk"]


# ---------------- money and wits ----------------

def _ctx(u: dict) -> int:
    return u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)


def usd(u: dict) -> float:
    return (u.get("input_tokens", 0) * PRICES["input"] + u.get("cache_read_input_tokens", 0) * PRICES["cache_read"]
            + u.get("cache_creation_input_tokens", 0) * PRICES["cache_write"]
            + u.get("output_tokens", 0) * PRICES["output"]) / 1e6


def _shape(t: dict) -> str:
    c = t["calls"][0]
    return common.shape(c["name"], c["input"])


def wits(sessions: list, alpha: float = 0.1) -> dict:
    """p(actual next shape | shape before) for every tool turn, from bigram counts. Leave-one-session-out when there
    are 3 or more sessions (a session never predicts itself), else in-sample (optimistic). Returns per-session lists
    of p and the mode."""
    seqs = [["^"] + [_shape(t) for t in s if t["calls"]] for s in sessions]
    vocab = {x for q in seqs for x in q[1:]} or {"?"}
    total: dict = {}
    for q in seqs:
        for a, b in zip(q, q[1:]):
            total.setdefault(a, {}).setdefault(b, 0)
            total[a][b] += 1
    loo = len([q for q in seqs if len(q) > 1]) >= 3
    ps = []
    for q in seqs:
        own: dict = {}
        if loo:
            for a, b in zip(q, q[1:]):
                own[(a, b)] = own.get((a, b), 0) + 1
        row = []
        for a, b in zip(q, q[1:]):
            ca = total.get(a, {})
            cab = ca.get(b, 0) - own.get((a, b), 0)
            n = sum(ca.values()) - sum(v for (x, _), v in own.items() if x == a)
            row.append((cab + alpha) / (n + alpha * len(vocab)))
        ps.append(row)
    return {"mode": "leave-one-session-out" if loo else "in-sample", "p": ps}


# ---------------- the lace's own verdicts ----------------

SAVES = {("deny", "pre-tool"): 1, ("block", "prompt"): 1}


def braces(days: float = 14) -> list:
    """fired.jsonl grouped by brace and kind, with the rough turns each saved: a refused call = 1 turn, a blocked
    prompt = 1 turn, everything else (context, message, a stop block) = 0 claimed."""
    from . import home
    p = os.path.join(home(), "lace", "fired.jsonl")
    cut = time.time() - days * 86400 if days and days > 0 else 0
    rows: dict = {}
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(r, dict) or float(r.get("t") or 0) < cut:
                    continue
                key = (str(r.get("brace")), str(r.get("kind")), str(r.get("event")))
                rows[key] = rows.get(key, 0) + 1
    except OSError:
        return []
    return [{"brace": b, "kind": k, "event": e, "n": n, "saved_turns": n * SAVES.get((k, e), 0)}
            for (b, k, e), n in sorted(rows.items(), key=lambda kv: (-kv[1], kv[0]))]


def _same_ask(a: dict, b: dict) -> bool:
    """Two inputs that ask for the same thing: their values (not the JSON keys, which every call shares) at least 80%
    alike."""
    x = " ".join(str(v) for _, v in sorted(a.items()))[:2000]
    y = " ".join(str(v) for _, v in sorted(b.items()))[:2000]
    return x == y or difflib.SequenceMatcher(None, x, y).ratio() >= 0.8


def check_saves(sessions: list, days: float = 14) -> dict:
    """The self-count (a refused call = 1 turn saved) against what the transcripts show next. A deny row in fired.jsonl
    names its tool call (since 2026-12-07); in the transcript, the call right after it either repeats the refused call
    (same tool, input values at least 80% alike: the refusal saved nothing and cost the turn) or does something else."""
    from . import home
    p = os.path.join(home(), "lace", "fired.jsonl")
    cut = time.time() - days * 86400 if days and days > 0 else 0
    denied = set()
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if (isinstance(r, dict) and r.get("kind") == "deny" and r.get("call")
                        and float(r.get("t") or 0) >= cut):
                    denied.add(str(r["call"]))
    except OSError:
        pass
    seen = retried = 0
    for s in sessions:
        calls = [c for t in s for c in t["calls"]]
        for i, c in enumerate(calls):
            if c["id"] in denied:
                seen += 1
                nxt = calls[i + 1] if i + 1 < len(calls) else None
                if nxt and nxt["name"] == c["name"] and _same_ask(c["input"], nxt["input"]):
                    retried += 1
    return {"denies_logged": len(denied), "found_in_transcripts": seen, "retried_next": retried,
            "not_retried": seen - retried}


# ---------------- the report ----------------

def _blank() -> dict:
    return {"turns": 0, "context": 0, "output": 0, "usd": 0.0}


def _add(row: dict, u: dict) -> None:
    row["turns"] += 1
    row["context"] += _ctx(u)
    row["output"] += u.get("output_tokens", 0)
    row["usd"] += usd(u)


def report(paths=None, days: float = 14) -> dict:
    """Everything the census knows, as data. `paths`: transcript files or folders (default: the projects folder)."""
    files = find(paths, days)
    sessions = [t for t in (read_file(f) for f in files) if t]
    classes = {k: _blank() for k in CLASSES + ["talk"]}
    total = _blank()
    other = {}
    for s in sessions:
        calls = [c for t in s for c in t["calls"]]
        for c, k in zip(calls, _classify_calls(calls)):
            if k == "other":
                h = other_head(c)
                other[h] = other.get(h, 0) + 1
        for t, k in zip(s, classify_turns(s)):
            _add(classes[k], t["usage"])
            _add(total, t["usage"])
    tool_turns = total["turns"] - classes["talk"]["turns"]
    for k, row in classes.items():
        row["share"] = round(row["turns"] / tool_turns, 4) if tool_turns and k != "talk" else None
        row["usd"] = round(row["usd"], 4)
    w = wits(sessions)
    pred, bits, n = _blank(), 0.0, 0
    for s, ps in zip(sessions, w["p"]):
        for t, p in zip([t for t in s if t["calls"]], ps):
            bits += -math.log2(p)
            n += 1
            if p >= 0.8:
                _add(pred, t["usage"])
    pred["share"] = round(pred["turns"] / n, 4) if n else 0.0
    pred["usd"] = round(pred["usd"], 4)
    fired = braces(days)
    waste = [k for k in CLASSES if k != "edit" and classes[k]["turns"]]
    targets = sorted(waste, key=lambda k: (-classes[k]["usd"], -classes[k]["turns"]))[:3]
    total["usd"] = round(total["usd"], 4)
    return {"files": len(files), "sessions": len(sessions), "turns": total["turns"], "tool_turns": tool_turns,
            "classes": classes, "total": total,
            "wits": {"mode": w["mode"], "turns": n, "mean_bits": round(bits / n, 3) if n else None,
                     "predictable": pred},
            "other_top": sorted(other.items(), key=lambda kv: -kv[1])[:10],
            "braces": fired, "saved_turns": sum(r["saved_turns"] for r in fired),
            "saves_checked": check_saves(sessions, days),
            "targets": [{"class": k, "usd": classes[k]["usd"], "turns": classes[k]["turns"],
                         "hint": TARGET_HINT[k]} for k in targets],
            "prices": dict(PRICES, note="list prices per million tokens (Opus 5.5), not a bill"), "days": days}


def _k(n: int) -> str:
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(n)


def text(r: dict) -> str:
    out = [f"census: {r['sessions']} sessions in {r['files']} files (last {r['days']:g} days), {r['turns']} model turns,"
           f" {r['tool_turns']} with tool calls; ${r['total']['usd']:.2f} at list prices"]
    if not r["turns"]:
        out.append("no transcripts with model turns found")
    else:
        out.append(f"  {'class':<8}{'turns':>7}{'share':>7}{'re-read':>9}{'output':>8}{'$':>9}")
        for k in CLASSES + ["talk"]:
            c = r["classes"][k]
            if not c["turns"]:
                continue
            share = f"{c['share'] * 100:.0f}%" if c["share"] is not None else "-"
            out.append(f"  {k:<8}{c['turns']:>7}{share:>7}{_k(c['context']):>9}{_k(c['output']):>8}{c['usd']:>9.2f}")
        w = r["wits"]
        if w["turns"]:
            p = w["predictable"]
            out.append(f"wits ({w['mode']}): {w['mean_bits']} bits per turn; predictable turns (p>=0.8, a rule could"
                       f" have made them): {p['turns']} = {p['share'] * 100:.0f}%, ${p['usd']:.2f}")
    if r.get("other_top"):
        out.append("still unnamed (other), by tool or first word: "
                   + ", ".join(f"{h} {n}" for h, n in r["other_top"][:6]))
    if r["braces"]:
        out.append(f"lace verdicts (rough turns saved: {r['saved_turns']}; deny/prompt block = 1, others 0 claimed):")
        for b in r["braces"][:8]:
            out.append(f"  {b['brace']:<14}{b['event']:<12}{b['kind']:<8}{b['n']:>5}  saved {b['saved_turns']}")
        c = r.get("saves_checked") or {}
        if c.get("found_in_transcripts"):
            out.append(f"  checked against the transcripts: {c['found_in_transcripts']} refused calls found, "
                       f"{c['retried_next']} retried at once (saved nothing), {c['not_retried']} not retried")
    if r["targets"]:
        out.append("brace targets (most $ outside edits):")
        for i, t in enumerate(r["targets"], 1):
            out.append(f"  {i}. {t['class']}: {t['turns']} turns, ${t['usd']:.2f} - {t['hint']}")
    return "\n".join(out[:40])


def report_cli(name: str, args: list, report, text) -> int:
    """`deck lace NAME [PATHS] [--days N] [--json]` for a reader of transcripts (census, uptake): one parser."""
    paths, as_json, days = [], False, 14.0
    it = iter(args)
    for a in it:
        if a == "--json":
            as_json = True
        elif a == "--days" or a.startswith("--days="):
            try:
                days = float(a.split("=", 1)[1] if "=" in a else next(it, "14"))
            except ValueError:
                print(f"deck lace {name}: --days takes a number")
                return 2
        else:
            paths.append(a)
    r = report(paths or None, days)
    blind = "" if paths else blind_here()
    if blind:
        r["blind"] = blind
    print(json.dumps(r, indent=1) if as_json else text(r) + (f"\nBLIND SPOT: {blind}" if blind else ""))
    return 0


def blind_here(base: str | None = None, now: float | None = None) -> str:
    """Why the counts above leave out the session asking ("" when they do not): a cloud session (CLAUDE_CODE_REMOTE)
    whose model turns are not written to this container's transcripts. Found 2026-12-07: a cloud session that had
    run hundreds of turns left one 245-byte line (a pr-link record) under ~/.claude/projects, so uptake said
    "deck commands: none" and "handoffs reached a later start: 0" while every command ran. The test is the evidence
    itself: no transcript here changed in the last 10 minutes with a model turn (output tokens) in it.
    Its limit: a `claude -p` Deck starts here (teacher, cascade) writes a transcript too, and one that answered in the
    last 10 minutes makes a blind session read as seen. In a cloud box they are not signed in (0 output tokens)."""
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return ""
    base = base or default_dir()
    now = time.time() if now is None else now
    for root, _, names in os.walk(base):
        for n in names:
            f = os.path.join(root, n)
            try:
                if not n.endswith(".jsonl") or now - os.path.getmtime(f) > 600:
                    continue
            except OSError:
                continue
            if any(t["usage"].get("output_tokens") for t in read_file(f)):  # a model really answered (an error
                return ""                                                    # record carries 0 output tokens)
    return ("this is a cloud session and no transcript here holds a model turn from the last 10 minutes: its own "
            "turns, tokens and start text are not counted; its deck calls are (deck/see/cloudcalls.py, in uptake)")


def cli(args: list) -> int:
    return report_cli("census", args, report, text)
