"""The cascade: a cheap model answers first, a check decides, and a bigger model is asked only when the check fails.

    deck cascade "QUESTION" [--check CHECK] [--rungs haiku,sonnet,opus] [--fresh] [--effort auto|none|LEVEL]
    deck cascade stats

Checks (code, no model): any (a non-empty answer with no "I can't"/"not sure") | json | json:KEY,KEY |
re:PATTERN | py (a ```python block that parses) | agree (the rung is asked twice; the two answers must match) |
string:NAME (a Deck string passes; the answer is in the file named by its {answer} arg).

Each call is `claude -p --model M --max-turns 1` in a child marked DECK_TEACHER_CHILD, so the child's own hooks
route nothing and start no cascade of their own. Calls stop at HOUR_CAP an hour and at the day's dollar cap
(config cascade_day_usd, default 1.00); DECK_NO_LAUNCH runs no model at all. A rung that failed its check
SKIP_AFTER of its last WINDOW times for a check kind is skipped for that kind (its tokens were wasted), and an
answer that passed is reused for the same question and check for CACHE_H hours (--fresh asks again).
"""
import ast
import hashlib
import json
import os
import re
import subprocess
import time

from deck.base import store

FILE = "cascade.jsonl"
RUNGS = ["haiku", "sonnet", "opus"]
HOUR_CAP = 20
DAY_USD = 1.00
SKIP_AFTER, WINDOW = 4, 5
CACHE_H = 24
CHECKS = ("any", "json", "re", "py", "agree", "string")
HEDGE = re.compile(r"\b(i can(?:no|')t|i am not sure|i'm not sure|i don't know|unable to|as an ai)\b", re.I)


def rows() -> list:
    out = []
    try:
        with open(store.path(FILE), encoding="utf-8") as f:
            for ln in f:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def _add(row: dict) -> None:
    with open(store.path(FILE), "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _call(model: str, text: str, effort: str = "") -> dict:
    """One model call: {"answer": str, "cost": usd}; {} when no call ran. Patched in tests.
    "local" is the free local model (deck/brace/local.py); any other rung is `claude -p`, at `effort` when given."""
    if model == "local":
        from deck.brace import local
        got = local.ask(text)
        return {"answer": "", "cost": 0.0, "error": got["error"]} if got.get("error") else \
            {"answer": got["answer"], "cost": 0.0}
    from deck.sessions import teacher
    if os.environ.get("DECK_NO_LAUNCH"):
        return {}
    from deck.brace import fuse
    blown = fuse.admit("cascade:" + model)
    if blown:
        return {"answer": "", "cost": 0.0, "error": blown}
    env = {**os.environ, teacher.CHILD: "1", "DECK_NO_LAUNCH": "1", "DECK_NO_AUTOSTART": "1"}
    cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--max-turns", "1"]
    if effort:
        cmd += ["--effort", effort]
    try:
        p = subprocess.run(cmd + [text], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300, stdin=subprocess.DEVNULL, env=env)
        res = json.loads(p.stdout or "{}")
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        from deck.base import errlog
        errlog.note("cascade.call", e)
        return {}
    if res.get("is_error"):
        return {"answer": "", "cost": float(res.get("total_cost_usd") or 0), "error": str(res.get("result"))[:200]}
    return {"answer": str(res.get("result") or ""), "cost": float(res.get("total_cost_usd") or 0)}


def kind_of(check: str) -> str:
    return check.split(":", 1)[0]


def passes(check: str, answer: str, second: str | None = None) -> tuple:
    """(ok, why): the check, in code."""
    a = answer.strip()
    if not a:
        return False, "empty answer"
    k, _, arg = check.partition(":")
    if k == "any":
        m = HEDGE.search(a)
        return (False, f"hedged: {m.group(0)!r}") if m else (True, "answered")
    if k == "json":
        i, j = a.find("{"), a.rfind("}")
        try:
            obj = json.loads(a[i:j + 1]) if i >= 0 else json.loads(a)
        except ValueError:
            return False, "not JSON"
        miss = [x for x in arg.split(",") if x and (not isinstance(obj, dict) or x not in obj)]
        return (False, "JSON lacks " + ",".join(miss)) if miss else (True, "JSON")
    if k == "re":
        return (True, "matches") if re.search(arg, a, re.S) else (False, f"does not match {arg!r}")
    if k == "py":
        m = re.search(r"```(?:python|py)?\n(.*?)```", a, re.S)
        if not m:
            return False, "no code block"
        try:
            ast.parse(m.group(1))
        except SyntaxError as e:
            return False, f"code does not parse: {e.msg} line {e.lineno}"
        return True, "code parses"
    if k == "agree":
        if second is None:
            return False, "no second answer"
        norm = lambda s: re.sub(r"\W+", " ", s.lower()).strip()
        return (True, "two answers agree") if norm(a) == norm(second) else (False, "two answers differ")
    if k == "string":
        from deck.run import runner
        p = store.path(os.path.join("cascade", "answer.txt"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(answer)
        code = runner.run(arg, {"answer": p}, yes=False, echo=lambda x: None, by="cascade")
        return (code == 0), f"string {arg} exit {code}"
    raise ValueError(f"cannot read check {check!r} (any json json:K re:P py agree string:NAME)")


def refuse(rs: list) -> str:
    from deck.sessions import teacher
    if os.environ.get(teacher.CHILD):
        return "inside a model call's own session"
    hour = time.time() - 3600
    if sum(1 for r in rs if r.get("type") == "call" and r.get("ts", 0) > hour) >= HOUR_CAP:
        return f"{HOUR_CAP} calls in the last hour"
    cap = float(store.config().get("cascade_day_usd", DAY_USD))
    day = time.strftime("%Y-%m-%d")
    spent = sum(float(r.get("cost") or 0) for r in rs if r.get("type") == "call"
                and time.strftime("%Y-%m-%d", time.localtime(r.get("ts", 0))) == day)
    if spent >= cap:
        return f"today's cascade spend ${spent:.2f} reached the cap ${cap:.2f}"
    return ""


def skipped(rung: str, check: str, rs: list) -> bool:
    """A rung that failed this check kind SKIP_AFTER of its last WINDOW tries is skipped (never the last rung)."""
    last = [r for r in rs if r.get("type") == "call" and r.get("model") == rung and r.get("kind") == kind_of(check)][-WINDOW:]
    return len(last) >= WINDOW and sum(not r.get("passed") for r in last) >= SKIP_AFTER


def key(question: str, check: str) -> str:
    return hashlib.sha256(f"{check}\n{question.strip()}".encode()).hexdigest()[:16]


def default_rungs() -> list:
    """config cascade_rungs, else haiku, sonnet, opus; a configured local model goes first (deck/brace/local.py)."""
    from deck.brace import local
    got = list(store.config().get("cascade_rungs", RUNGS))
    return got if "local" in got or local.usable() else ["local"] + got


def ask(question: str, check: str = "any", rungs: list | None = None, fresh: bool = False, echo=print,
        effort: str = "auto") -> dict:
    """{"answer", "model", "passed", "cost", "why"}. The answer of the first rung whose answer passes the check.
    effort: auto (deck/lace/think.py reads the question: low, medium or high), none, or a level. Cloud rungs are
    sent the question with secrets and personal data masked (deck/lace/egress.py) and the answer is unmasked;
    the local rung gets it as it is. An answer of the same meaning that passed the same check is reused
    (deck/brace/semcache.py); --fresh skips both caches."""
    from deck.brace import semcache
    from deck.lace import egress, think
    if not question.strip():
        raise ValueError("no question")
    if kind_of(check) not in CHECKS or (kind_of(check) in ("re", "string") and ":" not in check):
        raise ValueError(f"cannot read check {check!r} ({' '.join(CHECKS)}; re:P and string:NAME take an argument)")
    rungs = rungs or default_rungs()
    rs, k = rows(), key(question, check)
    if not fresh:
        for r in reversed(rs):
            if r.get("type") == "pass" and r.get("key") == k and time.time() - r.get("ts", 0) < CACHE_H * 3600:
                echo(f"cached: {r['model']} answered this {round((time.time() - r['ts']) / 60)} min ago (--fresh asks again)")
                return {"answer": r["answer"], "model": r["model"], "passed": True, "cost": 0.0, "why": "cached"}
        got = semcache.get(question, check)
        if got:
            echo(f"cached by meaning ({got['score']:.2f}): {got['model']} answered {got['q'][:60]!r}")
            return {"answer": got["a"], "model": got["model"], "passed": True, "cost": 0.0, "why": "cached by meaning"}
    eff = think.effort_for(question) if effort == "auto" else "" if effort in ("", "none") else effort
    masked, keys = egress.redact(question)
    if keys:
        echo(f"masked for cloud rungs: {', '.join(sorted(keys))}")
    spent, last = 0.0, {}
    for i, m in enumerate(rungs):
        if i + 1 < len(rungs) and skipped(m, check, rs):
            echo(f"{m}: skipped (failed {kind_of(check)} checks {SKIP_AFTER} of its last {WINDOW})")
            continue
        why = refuse(rs)
        if why:
            echo(f"stopped before {m}: {why}")
            break
        sent = question if m == "local" else masked
        got = _call(m, sent, eff) if m != "local" and eff else _call(m, sent)
        if not got:
            echo(f"{m}: no call ran (DECK_NO_LAUNCH, or claude is not on PATH)")
            break
        second = None
        if kind_of(check) == "agree":
            again = _call(m, sent, eff) if m != "local" and eff else _call(m, sent)
            second, got["cost"] = again.get("answer"), got["cost"] + again.get("cost", 0)
        if keys and m != "local":
            got["answer"] = egress.restore(got.get("answer", ""), keys)
            second = egress.restore(second, keys) if second is not None else None
        ok, why = passes(check, got.get("answer", ""), second) if not got.get("error") else (False, got["error"])
        spent += got["cost"]
        row = {"type": "call", "ts": round(time.time(), 1), "model": m, "kind": kind_of(check), "passed": ok,
               "cost": got["cost"], "why": why, "key": k}
        _add(row)
        rs.append(row)
        echo(f"{m}: {'PASS' if ok else 'fail'} ({why}) ${got['cost']:.4f}")
        last = {"answer": got.get("answer", ""), "model": m, "passed": ok, "cost": round(spent, 4), "why": why}
        if ok:
            _add({"type": "pass", "ts": row["ts"], "key": k, "model": m, "answer": got["answer"]})
            semcache.put(question, got["answer"], check, m)
            return last
    return last or {"answer": "", "model": "", "passed": False, "cost": round(spent, 4), "why": "no rung answered"}


def stats(rs: list | None = None) -> dict:
    """Per check kind and rung: tries, passes, dollars. Where the cheap rung passes, the big one was not paid for."""
    out = {}
    for r in rows() if rs is None else rs:
        if r.get("type") != "call":
            continue
        d = out.setdefault(r["kind"], {}).setdefault(r["model"], {"tries": 0, "passed": 0, "usd": 0.0})
        d["tries"] += 1
        d["passed"] += bool(r.get("passed"))
        d["usd"] = round(d["usd"] + float(r.get("cost") or 0), 4)
    return out


def main(a: list, as_json: bool = False) -> int:
    from deck.base.args import boolean as _bool, flag as _flag
    if a and a[0] == "stats":
        st = stats()
        if as_json:
            print(json.dumps(st))
            return 0
        for kind, by in st.items():
            print(kind + ": " + "; ".join(f"{m} {d['passed']}/{d['tries']} passed ${d['usd']:.3f}" for m, d in by.items()))
        if not st:
            print("no cascade calls yet")
        return 0
    check = _flag(a, "--check", "any")
    rungs = [x for x in (_flag(a, "--rungs", "") or "").split(",") if x] or None
    fresh = _bool(a, "--fresh")
    effort = _flag(a, "--effort", "auto") or "auto"
    q = " ".join(x for x in a if not x.startswith("--"))
    if not q:
        print('deck cascade "QUESTION" [--check any|json[:K,..]|re:P|py|agree|string:NAME] [--rungs a,b,c] [--fresh] '
              '[--effort auto|none|low|medium|high] | stats')
        return 2
    got = ask(q, check, rungs, fresh, echo=(lambda x: None) if as_json else print, effort=effort)
    if as_json:
        print(json.dumps(got, ensure_ascii=False))
    else:
        print(got["answer"] if got.get("passed") else f"no rung passed the {check} check" + (
            f"; last answer ({got['model']}):\n{got['answer']}" if got.get("answer") else ""))
    return 0 if got.get("passed") else 1
