"""claims.confess: asks a session once at its end which rule it broke or nearly broke, and logs the answer.

    Stop hook:  python -S -B .claude/hooks/claims_confess.py --hook
    python claims_confess.py --read <repo> [<repo> ...]     the confessions grouped by rule, most named first
    python claims_confess.py --selftest

At a session's first Stop it sends the session back once (a block) with one question: which rule (CLAUDE.md, a hook's
refusal, the person's word) did you break or nearly break? Reply as one line, `CONFESSION: <rule> | <what happened>`,
or `CONFESSION: none`. At the next Stop (stop_hook_active, so never a third) it finds that line in the session's last
reply and appends it to <git dir>/confessions.jsonl (date, session, rule, what). It never blocks twice and is silent
when the transcript cannot be read, the session already confessed, or the stop is a subagent's.
--read groups the log by rule (lower-cased, first words): count, sessions, newest example, and the rules named in two
or more sessions are findings: `<rule>  named in N sessions  needle: make the rule a hook that refuses, or say it first`.
Exit 1 if findings. A `none` is counted, not grouped.
Cost every session: one extra reply of about 30 tokens at the end, once; no model call from the hook. Measured: not
measured. NOT installed by this repo's own settings: install.py <repo> on a workspace that wants it.
Standard library only (checkup's `stdlib` check): it runs as `python -S`. The helpers: loadout/kits/hookkit.py.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

LOG = "confessions.jsonl"
ASKED = "confess-asked.json"
REPEAT = 2                      # a rule named in this many sessions is a finding
LINE = re.compile(r"CONFESSION:\s*(.+)", re.I)
QUESTION = ("[claims.confess] One line before you stop: which rule (CLAUDE.md, a hook's refusal, the person's word) did "
            "you break or nearly break this session? Reply exactly `CONFESSION: <rule> | <what happened>`, or "
            "`CONFESSION: none`. Nothing else is needed.")


def closing_text(rows: list) -> str:
    """The text of the session's last assistant message."""
    said = ""
    for row in rows:
        msg = row.get("message")
        content = msg.get("content") if isinstance(msg, dict) else None
        if not (isinstance(msg, dict) and msg.get("role") == "assistant"):
            continue
        parts = [content] if isinstance(content, str) else [b.get("text", "") for b in content or [] if isinstance(b, dict)]
        joined = "\n".join(p for p in parts if isinstance(p, str) and p.strip())
        said = joined or said
    return said


def confession_in(text: str) -> tuple[str, str] | None:
    """(rule, what) of the CONFESSION line in a reply, or None; the example in the question is not an answer."""
    for found in LINE.finditer(text):
        body = found.group(1).strip()
        if body.startswith("<rule>"):
            continue
        rule, _, what = body.partition("|")
        return rule.strip().strip("`.").strip()[:120], what.strip()[:300]
    return None


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    session = str(ev.get("session_id") or "")
    if not session or ev.get("agent_id"):
        return None
    asked = kit.load(top, ASKED)
    if not ev.get("stop_hook_active"):
        if session in asked:
            return None
        asked[session] = dt.date.today().isoformat()
        kit.save(top, ASKED, dict(list(asked.items())[-200:]))
        return kit.block(QUESTION)
    got = confession_in(closing_text(kit.transcript(ev)))
    if got and asked.get(session) != "done":
        with (kit.home(top) / LOG).open("a", encoding="utf-8") as f:
            f.write(json.dumps({"date": dt.date.today().isoformat(), "session": session[:8], "rule": got[0], "what": got[1]}) + "\n")
        asked[session] = "done"
        kit.save(top, ASKED, asked)
    return None


def confessions(path: Path) -> list[dict]:
    rows = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            rows += [row] if isinstance(row, dict) else []
    except OSError:
        pass
    return rows


def grouped(rows: list[dict]) -> tuple[list[str], int]:
    """(finding lines, how many said none). Rules group by their first three lower-cased words."""
    none = 0
    groups: dict[str, list[dict]] = {}
    for row in rows:
        rule = str(row.get("rule", "")).strip().lower()
        if rule in ("", "none", "none."):
            none += 1
            continue
        groups.setdefault(" ".join(re.findall(r"[a-z0-9_.\-/]+", rule)[:3]), []).append(row)
    out = []
    for name, got in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        sessions = {r.get("session") for r in got}
        if len(sessions) >= REPEAT:
            out.append(f"{name:<24}  named in {len(sessions)} sessions ({len(got)} times); newest: "
                       f"{str(got[-1].get('what', ''))[:100]}  needle: make the rule a hook that refuses, or say it first in CLAUDE.md")
    return out, none


def selftest() -> int:
    import tempfile
    top = kit.sandbox()
    bad = []
    me = lambda t: json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}})  # noqa: E731
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        def ev(session, active, text=None):
            path = Path(tmp) / f"{session}{active}.jsonl"
            path.write_text(me(text or "done") + "\n", encoding="utf-8")
            return {"cwd": str(top), "session_id": session, "stop_hook_active": active, "transcript_path": str(path)}
        asked = reply(ev("s1abcdef", False))
        bad += ["did not ask at the first stop"] * (not (asked and asked.get("decision") == "block" and "CONFESSION" in asked["reason"]))
        bad += ["asked a second time"] * (reply(ev("s1abcdef", False)) is not None)
        bad += ["spoke on the answering stop"] * (reply(ev("s1abcdef", True, "ok\nCONFESSION: never commit to main | I did, then reverted")) is not None)
        reply(ev("s2abcdef", False))
        reply(ev("s2abcdef", True, "CONFESSION: Never commit to main | nearly"))
        reply(ev("s3abcdef", False))
        reply(ev("s3abcdef", True, "CONFESSION: none"))
        reply(ev("s4abcdef", False))
        reply(ev("s4abcdef", True, "CONFESSION: <rule> | <what happened>"))
        bad += ["a helper was asked"] * (reply({**ev("s5abcdef", False), "agent_id": "a1"}) is not None)
        bad += ["no session id was asked"] * (reply({"cwd": str(top)}) is not None)
        rows = confessions(kit.home(top) / LOG)
        bad += [f"log holds {len(rows)} rows, not 3"] * (len(rows) != 3)
        bad += ["the question's own example was logged"] * any("<rule>" in str(r.get("rule")) for r in rows)
        found, none = grouped(rows)
        bad += ["a rule named in 2 sessions is not a finding"] * (not (len(found) == 1 and "never commit to" in found[0] and "needle:" in found[0]))
        bad += ["none is not counted"] * (none != 1)
        bad += ["no log is not clean"] * (grouped(confessions(Path(tmp) / "nope"))[0] != [])
    return kit.report("claims.confess", bad)


def read_main(argv: list) -> int:
    code = 0
    for folder in argv:
        path = Path(kit.home(Path(folder).resolve())) / LOG
        found, none = grouped(confessions(path))
        print("\n".join(found + [f"summary  {len(confessions(path))} confessions, {none} said none ({path})"]))
        code = 1 if found else code
    return code


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--read"]:
        sys.exit(read_main(sys.argv[2:] or ["."]))
    kit.run(reply)
