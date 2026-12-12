"""ledger - every time Max said yes (or no, or "yes but"), paired with what he was saying it to.

"Max approved that" is a claim about a transcript. This reads the transcripts, finds each message Max typed
that answers the assistant (short replies, or ones that open with an approval or refusal word), and pairs it
with the assistant's last question or suggestion before it:

  YES       yes / ok / go / do it / approved / proceed / sure ... and nothing limiting it
  PARTIAL   a yes with a limit: "yes but", "only", "except", "just the", "not the", numbers picked from a list
  NO        no / don't / stop / not now / skip ...

    python ledger.py [--days 14] [--session ID-PREFIX] [--grep WORD] [--kind YES|NO|PARTIAL] [--out FILE.jsonl]
    python ledger.py --selftest
Stdlib only. Read-only on transcripts; --out writes one JSON line per approval. The suggestion is quoted
from the transcript as data, and an approval covers what it answered, nothing wider (see consent-scope).
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import time
from pathlib import Path

HOME = Path.home()
YES = re.compile(r"^\W*(y(es|ep|eah|up)?|ok(ay)?|sure|go( ahead)?|do (it|that|both|all|them)|approved?|proceed|"
                 r"confirmed?|sounds good|fine|correct|right|please do|go for it|ship it|lgtm|agreed)\b", re.I)
NO = re.compile(r"^\W*(no|nope|don'?t|do not|stop|wait|not now|skip|cancel|never mind|hold)\b", re.I)
LIMIT = re.compile(r"\b(but|only|except|just the|not the|without|instead)\b|^\W*\d+(\s*[,&+]\s*\d+)+\b", re.I)
SHORT = 60  # chars: a reply this short that is not a question is read as an answer


def user_text(msg: dict) -> str:
    if msg.get("type") == "attachment":    # a reply typed while Claude worked (queued_command); missed before 2026-10-28
        a = msg.get("attachment") or {}
        o = a.get("origin") if isinstance(a, dict) else None
        if (isinstance(a, dict) and a.get("type") == "queued_command" and a.get("commandMode") == "prompt"
                and isinstance(a.get("prompt"), str) and (not isinstance(o, dict) or o.get("kind", "human") == "human")):
            return a["prompt"].strip()
        return ""
    if msg.get("type") != "user" or msg.get("isMeta"):
        return ""
    c = (msg.get("message") or {}).get("content")
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return ""
        c = " ".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
    t = str(c or "").strip()
    return "" if t.startswith(("<", "Caveat:", "This session is being continued")) else t


def assistant_text(msg: dict) -> str:
    if msg.get("type") != "assistant":
        return ""
    c = (msg.get("message") or {}).get("content") or []
    return "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text").strip()


def kind(reply: str) -> str:
    """YES | PARTIAL | NO | '' (not an answer)."""
    head = reply.strip()
    if NO.match(head):
        return "NO"
    numbered = re.match(r"^\W*\d+(\s*[,&+]\s*\d+)*\W*$", head)
    if YES.match(head) or numbered:
        return "PARTIAL" if LIMIT.search(head) or numbered else "YES"
    return ""


def suggestion(text: str) -> str:
    """The assistant's last question, else its last line - what a reply answers."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    qs = [l for l in lines if l.rstrip("*_ ").endswith("?")]
    return (qs[-1] if qs else (lines[-1] if lines else ""))[:300]


def scan(projects: Path, days: float, session: str = "") -> list:
    cutoff, rows = time.time() - days * 86400, []
    since = time.strftime("%Y-%m-%dT%H:%M", time.gmtime(cutoff))
    for f in sorted(projects.glob("*/*.jsonl")):
        if f.stat().st_mtime < cutoff or not f.stem.startswith(session):
            continue
        last = ""
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"assistant"' not in line and '"user"' not in line and '"queued_command"' not in line:
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            a = assistant_text(msg)
            if a:
                last = a
                continue
            u = user_text(msg)
            k = kind(u) if u and (len(u) <= SHORT or kind(u)) else ""
            when = str(msg.get("timestamp", ""))[:16]
            if k and last and (not when or when >= since):
                rows.append({"when": when, "session": f.stem[:8], "kind": k, "reply": u[:200],
                             "more": len(u) > SHORT, "to": suggestion(last)})
                last = ""  # one answer per suggestion
    return rows


def _selftest() -> bool:
    ok = {}
    ok["'yes' -> YES"] = kind("yes") == "YES"
    ok["'go ahead and push' -> YES"] = kind("go ahead and push") == "YES"
    ok["'yes but not the deletes' -> PARTIAL"] = kind("yes but not the deletes") == "PARTIAL"
    ok["'1, 3' -> PARTIAL"] = kind("1, 3") == "PARTIAL"
    ok["'don't push yet' -> NO"] = kind("don't push yet") == "NO"
    ok["'why is it red' -> not an answer"] = kind("why is it red") == ""
    ok["'yesterday' is not yes"] = kind("yesterday it broke") == ""
    ok["last question is the suggestion"] = suggestion("Built it.\nShall I push?\nDetails below.") == "Shall I push?"
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "proj"
        p.mkdir()
        def a(t): return {"type": "assistant", "message": {"content": [{"type": "text", "text": t}]}}
        def u(t, **kw): return {"type": "user", "timestamp": "2026-10-27T01:02:03Z", "message": {"content": t}, **kw}
        lines = [a("Install rule-edit-gate as a hook?"), u("yes"),
                 u("yes", isMeta=True),
                 {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}},
                 a("Delete the 4 unused rules?"), u("<command-name>/x</command-name>"), u("no, keep them")]
        (p / "abcdef12-x.jsonl").write_text("\n".join(json.dumps(l) for l in lines), encoding="utf-8")
        rows = scan(Path(td), 30)
        ok["pairs yes with its question"] = rows[:1] and rows[0]["kind"] == "YES" and "rule-edit-gate" in rows[0]["to"]
        ok["meta, tool results and commands skipped"] = len(rows) == 2
        ok["no paired with its question"] = rows[-1]["kind"] == "NO" and "unused rules" in rows[-1]["to"]
        ok["session filter"] = scan(Path(td), 30, "zzz") == []
        ok["long reply flagged +more"] = not rows[0]["more"] and kind("yes and also rebuild the whole index from scratch tonight please") == "YES"
        ok["old message outside window dropped"] = scan(Path(td), 0.0001) == []
        def q(t, kind="human"): return {"type": "attachment", "timestamp": "2026-10-27T01:03:00Z", "attachment": {
            "type": "queued_command", "commandMode": "prompt", "prompt": t, "origin": {"kind": kind}}}
        (p / "abcdef12-x.jsonl").write_text("\n".join(json.dumps(l) for l in [
            a("Push the fix?"), q("yes", "task-notification"), q("yes go ahead")]), encoding="utf-8")
        rows = scan(Path(td), 30)
        ok["a reply typed mid-turn (queued) is heard; a non-human one is not"] = (
            len(rows) == 1 and rows[0]["kind"] == "YES" and rows[0]["reply"] == "yes go ahead")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(bool(v) for v in ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    opt = lambda k, d="": argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    rows = scan(HOME / ".claude" / "projects", float(opt("--days", "14")), opt("--session"))
    if opt("--kind"):
        rows = [r for r in rows if r["kind"] == opt("--kind").upper()]
    if opt("--grep"):
        w = opt("--grep").lower()
        rows = [r for r in rows if w in r["to"].lower() or w in r["reply"].lower()]
    if opt("--out"):
        Path(opt("--out")).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    for r in rows:
        more = "+" if r["more"] else " "  # + = the reply goes on: read it whole, it may add a new ask or a limit
        print(f"{r['when']} {r['session']} {r['kind']:<7}{more}\"{r['reply'][:60]}\"  <- {r['to'][:140]}")
    counts = {k: sum(r["kind"] == k for r in rows) for k in ("YES", "PARTIAL", "NO")}
    print(f"{len(rows)} answer(s): " + ", ".join(f"{k} {n}" for k, n in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
