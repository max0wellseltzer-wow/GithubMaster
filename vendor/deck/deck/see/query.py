"""deck q: ask Deck's records a question in one command instead of reading JSON or logs.

    deck q SOURCE [FIELD OP VALUE]... [by FIELD] [count] [last N] [fields A,B,...] [--json]

SOURCE: a list in the state (tasks, runs, sessions, notes, decisions, log, queue, projects) or a log in DECK_HOME
(journal, errors, nearmiss, teacher, fired = the lace's verdicts, lace-errors). OP: = != > >= < <= ~ (contains, any
case). Numbers compare as numbers. `by FIELD` counts rows per value; `count` prints how many; `last N` keeps the newest
N; `fields` picks columns. Examples:
    deck q runs ok = false last 5 fields string,secs
    deck q sessions status = working count
    deck q fired by brace
    deck q tasks status != done fields id,title,status
Read-only. The answer is the record itself, so a number a session reports can cite the query that gave it.
"""
import json
import os

from deck.base import core, store

LOGS = {"journal": "journal.jsonl", "errors": "errors.jsonl", "nearmiss": "nearmiss.jsonl",
        "teacher": "teacher.jsonl", "fired": os.path.join("lace", "fired.jsonl"),
        "lace-errors": os.path.join("lace", "errors.log"), "trees": "trees.jsonl", "cascade": "cascade.jsonl"}
OPS = ("!=", ">=", "<=", "=", ">", "<", "~")
MAX_ROWS = 50


def rows(source: str) -> list:
    if source in LOGS:
        p = store.path(LOGS[source])
        out = []
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for ln in f:
                    try:
                        r = json.loads(ln)
                    except ValueError:
                        r = {"line": ln.rstrip("\n")}
                    out.append(r if isinstance(r, dict) else {"value": r})
        except OSError:
            pass
        return out
    s = core.state()
    if source not in s:
        raise KeyError(source)
    v = s[source]
    if isinstance(v, dict):
        return [{"id": k, **(x if isinstance(x, dict) else {"value": x})} for k, x in v.items()]
    return [x if isinstance(x, dict) else {"value": x} for x in v]


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def match(r: dict, field: str, op: str, want: str) -> bool:
    have = r.get(field)
    if op == "~":
        return want.lower() in json.dumps(have, ensure_ascii=False).lower() if have is not None else False
    hs = "" if have is None else (str(have).lower() if isinstance(have, bool) else str(have))
    a, b = _num(have), _num(want)
    if op in ("=", "!="):
        same = (a == b) if a is not None and b is not None and not isinstance(have, bool) else hs == want
        return same if op == "=" else not same
    if a is None or b is None:
        return False
    return {">": a > b, ">=": a >= b, "<": a < b, "<=": a <= b}[op]


def run(args: list) -> dict:
    if not args:
        raise ValueError("deck q SOURCE [FIELD OP VALUE]... [by FIELD] [count] [last N] [fields A,B]")
    src, rest = args[0], list(args[1:])
    got = rows(src)
    by = fields = None
    count, last = False, 0
    i = 0
    while i < len(rest):
        w = rest[i]
        if w == "by" and i + 1 < len(rest):
            by, i = rest[i + 1], i + 2
        elif w == "count":
            count, i = True, i + 1
        elif w == "last" and i + 1 < len(rest):
            last, i = int(rest[i + 1]), i + 2
        elif w == "fields" and i + 1 < len(rest):
            fields, i = rest[i + 1].split(","), i + 2
        elif i + 2 < len(rest) and rest[i + 1] in OPS:
            got, i = [r for r in got if match(r, w, rest[i + 1], rest[i + 2])], i + 3
        else:
            op = next((o for o in OPS if o in w), None)
            if not op:
                raise ValueError(f"deck q: cannot read '{w}' (FIELD OP VALUE, by F, count, last N, fields A,B)")
            f, v = w.split(op, 1)
            got, i = [r for r in got if match(r, f, op, v)], i + 1
    if last:
        got = got[-last:]
    if by:
        tally = {}
        for r in got:
            k = json.dumps(r.get(by), ensure_ascii=False) if not isinstance(r.get(by), str) else r.get(by)
            tally[k] = tally.get(k, 0) + 1
        return {"by": by, "groups": sorted(tally.items(), key=lambda kv: -kv[1])}
    if count:
        return {"count": len(got)}
    if fields:
        got = [{k: r.get(k) for k in fields} for r in got]
    return {"rows": got}


def main(a: list, as_json: bool = False) -> int:
    try:
        out = run(a)
    except KeyError as e:
        print(f"deck q: no source {e}. Sources: state lists ({', '.join(sorted(core.state()))}) or logs "
              f"({', '.join(LOGS)})")
        return 2
    except ValueError as e:
        print(str(e))
        return 2
    if as_json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    elif "count" in out:
        print(out["count"])
    elif "groups" in out:
        for k, n in out["groups"][:MAX_ROWS]:
            print(f"{n:6}  {k}")
    else:
        rs = out["rows"]
        for r in rs[-MAX_ROWS:]:
            print(json.dumps(r, ensure_ascii=False)[:300])
        if len(rs) > MAX_ROWS:
            print(f"(newest {MAX_ROWS} of {len(rs)}; add last N or a filter)")
        if not rs:
            print("no rows")
    return 0
