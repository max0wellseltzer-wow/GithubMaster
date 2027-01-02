"""prophet: how many model turns could Deck have answered before the model asked? (branch prediction for tool calls)

Every model turn re-reads the whole context, so a turn whose only job is to fetch something costs about the context
size at the cache-read price, whatever the fetch returns. Many such turns are predictable from the turn before:
a Grep that names 2 files is followed by a Read of one of them; a Read is followed by a Read of the same file further
on. A rule that sees turn N's calls and results and appends the likely next result to turn N would save turn N+1.

This tool replays real transcripts against a set of such rules and prints, per rule: how often it would fire, how
often the model's next turn was exactly the predicted fetch (hit), the context tokens those turns re-read (saved),
and the bytes a fire would add (cost, paid by every later turn until compaction). No rule is switched on here; it
measures which rules would pay.

    deck lace prophet [PATH...] [--days N] [--json]
"""
import json
import re

NAME = "prophet"
ABOUT = "replays transcripts: which next tool calls were predictable from the turn before, and what answering early saves"

READ_ONLY = ("Read", "Grep", "Glob", "LS")
PATH_RX = re.compile(r"(?:[A-Za-z]:)?[\w./\\-]+\.\w{1,6}")
TEST_RX = re.compile(r"\b(?:pytest|unittest|npm (?:run )?test|cargo test|go test|ctest|make test)\b")
OUT_TURN = 80  # output tokens a fetch-only turn writes (the call itself), at 5x input price
ADD_BYTES = {"grep_read": 6000, "glob_read": 6000, "read_more": 8000, "edit_check": 1500, "fail_read": 3000}


def _turns(path: str) -> list:
    """Transcript -> [{"calls": [(name, input, result_text, error)], "ctx": tokens re-read}], one per assistant id."""
    turns, by_id, by_call = [], {}, {}
    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return []
    with f:
        for ln in f:
            if '"message"' not in ln:
                continue
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            msg = rec.get("message") if isinstance(rec, dict) else None
            if not isinstance(msg, dict):
                continue
            content = msg.get("content") if isinstance(msg.get("content"), list) else []
            if msg.get("role") == "assistant":
                mid = msg.get("id") or str(len(turns))
                t = by_id.get(mid)
                if t is None:
                    t = by_id[mid] = {"calls": [], "ctx": 0}
                    turns.append(t)
                u = msg.get("usage") or {}
                t["ctx"] = max(t["ctx"], sum(int(u.get(k) or 0) for k in (
                    "input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
                for p in content:
                    if isinstance(p, dict) and p.get("type") == "tool_use":
                        c = [str(p.get("name") or ""), p.get("input") if isinstance(p.get("input"), dict) else {},
                             "", False]
                        t["calls"].append(c)
                        by_call[str(p.get("id"))] = c
            elif msg.get("role") == "user":
                for p in content:
                    if isinstance(p, dict) and p.get("type") == "tool_result":
                        c = by_call.get(str(p.get("tool_use_id")))
                        if c is None:
                            continue
                        body = p.get("content")
                        if isinstance(body, list):
                            body = "\n".join(str(b.get("text") or "") for b in body if isinstance(b, dict))
                        c[2] = str(body or "")[:20000]
                        c[3] = bool(p.get("is_error"))
    return [t for t in turns if t["calls"]]


def _norm(p: str) -> str:
    return str(p or "").replace("\\", "/").lower()


def _paths_in(text: str) -> set:
    return {_norm(m) for m in PATH_RX.findall(text or "")}


def predict(prev: list) -> dict:
    """Turn N's calls -> {rule: predicted next call key}. A key is ("read", path) or ("cmd", command)."""
    out = {}
    for name, inp, res, err in prev:
        if name == "Grep" and not err:
            files = [_norm(x) for x in (res or "").splitlines() if PATH_RX.fullmatch(x.strip() or "-")]
            if 0 < len(files) <= 3 and inp.get("output_mode", "files_with_matches") == "files_with_matches":
                out["grep_read"] = {("read", f) for f in files}
        elif name == "Glob" and not err:
            files = [_norm(x) for x in (res or "").splitlines() if x.strip()]
            if 0 < len(files) <= 3:
                out["glob_read"] = {("read", f) for f in files}
        elif name == "Read" and not err and inp.get("limit"):
            out["read_more"] = {("read", _norm(inp.get("file_path")))}
        elif name in ("Edit", "Write", "MultiEdit"):
            out.setdefault("edit_check", set())
        elif name in ("Bash", "PowerShell") and err:
            files = _paths_in(res)
            if files:
                out["fail_read"] = {("read", f) for f in list(files)[:3]}
    return out


def _key(call: list):
    name, inp = call[0], call[1]
    if name == "Read":
        return ("read", _norm(inp.get("file_path")))
    if name in ("Bash", "PowerShell"):
        return ("cmd", str(inp.get("command") or "").strip())
    return (name.lower(), json.dumps(inp, sort_keys=True))


def _hit(pred: set, nxt: list) -> bool:
    """The next turn only fetched what was predicted (a read of a predicted path, matched by suffix)."""
    if not nxt or not all(c[0] in READ_ONLY for c in nxt):
        return False
    for c in nxt:
        k = _key(c)
        if k[0] != "read" or not any(k[1].endswith(p[1]) or p[1].endswith(k[1]) for p in pred if p[1]):
            return False
    return True


def replay(paths=None, days: float = 14) -> dict:
    from deck.lace import census
    rules = {r: {"fires": 0, "hits": 0, "saved_ctx": 0, "cost_bytes": 0, "saved_units": 0.0, "cost_units": 0.0}
             for r in ADD_BYTES}
    tot = {"sessions": 0, "turns": 0, "ctx": 0, "fetch_turns": 0, "fetch_ctx": 0}
    for fp in census.find(paths, days):
        turns = _turns(fp)
        if not turns:
            continue
        tot["sessions"] += 1
        checks = []  # this session's check commands, for edit_check
        for i, t in enumerate(turns):
            tot["turns"] += 1
            tot["ctx"] += t["ctx"]
            if all(c[0] in READ_ONLY for c in t["calls"]):
                tot["fetch_turns"] += 1
                tot["fetch_ctx"] += t["ctx"]
            for c in t["calls"]:
                if c[0] in ("Bash", "PowerShell") and TEST_RX.search(str(c[1].get("command") or "")):
                    checks.append(str(c[1].get("command")).strip())
            if i + 1 >= len(turns):
                continue
            nxt = turns[i + 1]
            for rule, pred in predict(t["calls"]).items():
                if rule == "edit_check":
                    if not checks:
                        continue
                    pred = {("cmd", checks[-1])}
                    hit = len(nxt["calls"]) == 1 and _key(nxt["calls"][0]) in pred
                else:
                    hit = _hit(pred, nxt["calls"])
                r = rules[rule]
                r["fires"] += 1
                r["cost_bytes"] += ADD_BYTES[rule]
                # the added text: one cache write (1.25), then a cache read (0.1) on every later turn
                r["cost_units"] += ADD_BYTES[rule] / 4 * (1.25 + 0.1 * (len(turns) - i - 2))
                if hit:
                    r["hits"] += 1
                    r["saved_ctx"] += nxt["ctx"]
                    r["saved_units"] += nxt["ctx"] * 0.1 + OUT_TURN * 5
    return {"days": days, **tot, "rules": rules}


def text(r: dict) -> str:
    out = [f"prophet, last {r['days']:g} days: {r['sessions']} sessions, {r['turns']} tool turns, "
           f"{r['ctx']:,} context tokens re-read",
           f"fetch-only turns (Read/Grep/Glob alone): {r['fetch_turns']} "
           f"({100 * r['fetch_turns'] // max(r['turns'], 1)}%), {r['fetch_ctx']:,} context tokens"]
    out.append(f"{'rule':<11}{'fires':>7}{'hits':>7}{'prec':>6}{'saved':>12}{'cost':>12}  verdict")
    for k, v in sorted(r["rules"].items(), key=lambda x: -(x[1]["saved_units"] - x[1]["cost_units"])):
        out.append(f"{k:<11}{v['fires']:>7}{v['hits']:>7}{100 * v['hits'] // max(v['fires'], 1):>5}%"
                   f"{int(v['saved_units']):>12,}{int(v['cost_units']):>12,}  "
                   f"{'PAYS' if v['saved_units'] > v['cost_units'] else 'costs more'}")
    out.append("units: input-token equivalents. saved = each predicted turn's context at cache read (0.1) + its call at "
               "output price; cost = the added text written once (1.25) and re-read (0.1) on every later turn.")
    return "\n".join(out)


def cli(args: list) -> int:
    paths, as_json, days = [], False, 14.0
    it = iter(args)
    for a in it:
        if a == "--json":
            as_json = True
        elif a == "--days" or a.startswith("--days="):
            try:
                days = float(a.split("=", 1)[1] if "=" in a else next(it, "14"))
            except ValueError:
                print("deck lace prophet: --days takes a number")
                return 2
        else:
            paths.append(a)
    r = replay(paths or None, days)
    print(json.dumps(r, indent=1) if as_json else text(r))
    return 0
