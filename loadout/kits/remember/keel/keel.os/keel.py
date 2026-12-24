"""keel - a folder's working memory kept by code: data on disk, a small register in context, obligations enforced.

The idea (Max, 2026-12-18: "a context / data system: not all data has to be used as context"):
  DATA (on disk, <git dir>/keel/journal.jsonl, append-only, never tracked, never read whole by the model):
    every owner prompt word for word, the files each session edited, the checks it ran and how they ended,
    obligations (todo / done / defer) and notes. Hooks write it, so nothing depends on the model copying it.
  CONTEXT (what the model sees): a projection, and only where the context lacks it:
    - SessionStart (startup, resume, /clear, compaction): the REGISTER - the owner's words from earlier sessions
      (oldest first, the later one wins), open obligations, last session's edits and its last check. Budgeted: what
      does not fit stays data behind a pointer (`keel.py show N`).
    - UserPromptSubmit: silent, unless the new prompt looks like it overrides earlier owner words; then the earlier
      sentence is set beside it (CONFLICT CHECK), so the newer ruling wins on purpose, not by luck.
  ACTION (a hook acting, not a line asking):
    - Stop: refused while an obligation is open: one for now, or one a session before this one left for later
      (at most 3 refusals with no progress, so a stuck session is never trapped). A session that edited files and
      recorded nothing is asked, once, to leave what a later session needs.

    python keel.py todo [--later] TEXT     an obligation; --later: the owner gave it to a later session
    python keel.py done N [EVIDENCE]       close it, saying what shows it is done
    python keel.py defer N [WHY]           the owner gave it to a later session: it stays open, for the next one
    python keel.py drop N [WHY]            the owner cancelled it
    python keel.py note TEXT               a decision or fact a later session needs
    python keel.py show N | list | find WORDS | register
    python keel.py --selftest
As a hook it reads the event on stdin (SessionStart, UserPromptSubmit, PostToolUse, Stop). Stdlib and hookkit only.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[3]))      # loadout/kits, when run from the piece's own folder
import hookkit  # noqa: E402

ASK_BUDGET = int(os.environ.get("KEEL_ASK_CHARS", "9000"))      # earlier owner words shown at a start, in characters
ASK_CAP = 1500                                                   # an old ask past the budget is cut here, with a pointer
MAX_BLOCKS = 3
CHECK = re.compile(r"\b(pytest|unittest|tox|nox|npm (run )?test|yarn test|pnpm test|go test|cargo test|make (test|check)"
                   r"|jest|vitest|mocha|rspec|phpunit|ctest|gradlew? test|mvn test|dotnet test|selftest|verify\w*\.py)\b")
FAILED = re.compile(r"\b(FAILED|FAIL:|ERROR:|Traceback|AssertionError|\d+ failed|npm ERR)", re.I)
CUES = re.compile(r"\b(instead|replaces?|replaced|wrong|no longer|not|rather|actually|changes?|changed|now|correction|"
                  r"override|anymore|stays?|only)\b", re.I)
SELF = re.compile(r"\b(i (should|meant to|wanted to) (have )?(say|said)|i meant|what i meant|scratch that|correction:|to correct "
                  r"myself|i misspoke|let me rephrase)\b", re.I)   # the owner correcting their own last words
COMMON = set("the a an and or of to in on for is are be it this that with as at by from not no but if then than so do does "
             "was were will shall must should may can any all each only also into per its their them they you your we our "
             "use used when what which who where how have has had been being there here these those very more most less "
             "same other such some one two three now stays instead change changes".split())
KEEL = "python3 .claude/hooks/keel.py"


# ---------- the journal (data) ----------

def keel_dir(top: Path) -> Path:
    d = hookkit.home(top) / "keel"
    d.mkdir(parents=True, exist_ok=True)
    return d


def journal(top: Path) -> list:
    p = keel_dir(top) / "journal.jsonl"
    out = []
    if p.is_file():
        for line in p.read_text(encoding="utf-8", errors="replace").split("\n"):       # not splitlines: U+2028 in a text is no new row
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def append(top: Path, **rec) -> dict:
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), **rec}
    with (keel_dir(top) / "journal.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def fresh_number(recs: list) -> int:
    return 1 + max([x.get("n", 0) for x in recs] or [0])


# ---------- projections (what may become context) ----------

def obligations(recs: list) -> dict:
    """By number: text, later, sid, status (open / done / dropped), note."""
    out = {}
    for x in recs:
        k = x.get("kind")
        if k == "todo":
            out[x["n"]] = {"text": x["text"], "later": x.get("later", False), "sid": x.get("sid", ""), "status": "open",
                           "note": ""}
        elif k == "defer" and x.get("ref") in out:      # handed on: open, and owed by the sessions after this one
            out[x["ref"]].update(later=True, sid=x.get("sid", ""), note="handed on: " + x.get("text", ""))
        elif k in ("done", "drop") and x.get("ref") in out:
            out[x["ref"]].update(status="done" if k == "done" else "dropped", note=x.get("text", ""))
    return out


def owed(recs: list, sid: str) -> list:
    """Open obligations a stop must wait for: one for now, or one for later that an earlier session left."""
    return [(n, o) for n, o in obligations(recs).items()
            if o["status"] == "open" and (not o["later"] or o["sid"] != sid)]


def owner_words(recs: list) -> list:
    return [x for x in recs if x.get("kind") == "ask"]


def register(recs: list, sid: str = "") -> str:
    """The context projection of the journal. A journal with nothing from earlier sessions: the usage line only."""
    use = (f"KEEL: this folder's working memory is kept by code (owner's words, edits, checks, obligations), shown to "
           f"every later session. Work left for a later session: `{KEEL} todo --later \"...\"`; close one: "
           f"`{KEEL} done N \"evidence\"`; a decision a later session needs: `{KEEL} note \"...\"`. "
           "A stop is refused while an obligation is open.")
    earlier = [a for a in owner_words(recs) if a.get("sid") != sid]
    obl = obligations(recs)
    notes = [x for x in recs if x.get("kind") == "note"]
    if not earlier and not obl and not notes:
        return use
    lines = [use, ""]
    if earlier:
        lines.append("OWNER'S WORDS from earlier sessions, oldest first. Where two differ, the LATER one wins:")
        budget, shown = ASK_BUDGET, []
        for a in reversed(earlier):                                  # the newest words are kept whole first
            text = a["text"].strip()
            if budget <= 0:
                text = f"[{len(a['text'])} chars; {KEEL} show {a['n']}]"
            elif len(text) > max(budget, ASK_CAP):
                text = text[:ASK_CAP] + f" ... [cut; whole: {KEEL} show {a['n']}]"
            entry = f"#{a['n']} ({a['t'][:16]}, session {a.get('sid', '')[:6]}):\n{text}"
            budget -= len(entry)                                     # the header line counts too
            shown.append(entry)
        lines += list(reversed(shown)) + [""]
    opn = [(n, o) for n, o in obl.items() if o["status"] == "open"]
    if opn:
        lines.append(f"OPEN OBLIGATIONS (yours now unless the owner says otherwise; close each with `{KEEL} done N`):")
        lines += [f"  #{n} {o['text']}" + (f" ({o['note'][:160]})" if o["note"] else "") for n, o in opn]
    closed = [(n, o) for n, o in obl.items() if o["status"] != "open"][-8:]
    if closed:
        lines.append("CLOSED: " + "; ".join(f"#{n} {o['status']}: {o['text'][:80]}" + (f" ({o['note'][:80]})" if o["note"] else "")
                                           for n, o in closed))
    if notes:
        lines.append("NOTES left by earlier sessions:")
        lines += [f"  #{x['n']} {x['text']}" for x in notes[-12:]]
    prev = [x for x in recs if x.get("sid") and x.get("sid") != sid and x.get("kind") in ("edit", "check")]
    if prev:
        last = prev[-1]["sid"]
        edits = list(dict.fromkeys(x["path"] for x in recs if x.get("kind") == "edit" and x.get("sid") == last))
        checks = [x for x in recs if x.get("kind") == "check" and x.get("sid") == last]
        if edits:
            lines.append("LAST SESSION EDITED: " + ", ".join(edits[:25]) + (" ..." if len(edits) > 25 else ""))
        if checks:
            c = checks[-1]
            lines.append(f"ITS LAST CHECK: `{c['cmd'][:160]}` -> {'FAILED' if c.get('failed') else 'passed'}"
                         + (f": {c['tail'][-200:]}" if c.get("failed") else ""))
    return "\n".join(lines).strip()


def salient(text: str) -> set:
    return {w for w in re.findall(r"[a-z_][a-z0-9_.]{2,}", text.lower()) if w not in COMMON}


def clauses(text: str) -> list:
    return [s.strip() for s in re.split(r"(?<=[.!?;:])\s+|\n+", text) if len(s.strip()) > 12]


def overrides(prompt: str, earlier: list, limit: int = 3) -> list:
    """Clauses of a new prompt that carry a change cue, each paired with the earlier owner clause it most overlaps."""
    found = []
    for s in clauses(prompt):
        ts = salient(s)
        if SELF.search(s) and earlier:          # a self-correction names no rule: it amends the newest earlier ask
            last = earlier[-1]
            o = max(clauses(last["text"]) or [last["text"]], key=lambda c: len(ts & salient(c)))
            found.append((s, last["n"], o, 1.0))
            continue
        if not CUES.search(s) or len(ts) < 3:
            continue
        best, score = None, 0.0
        for a in earlier:
            for o in clauses(a["text"]):
                to = salient(o)
                shared = ts & to
                j = len(shared) / max(1, len(ts | to))
                if len(shared) >= 3 and j > score:
                    best, score = (a["n"], o), j
        if best and score >= 0.12:
            found.append((s, best[0], best[1], score))
    found.sort(key=lambda f: -f[3])
    return found[:limit]


# ---------- the hook ----------

def answer(ev: dict):
    name, sid = ev.get("hook_event_name", ""), ev.get("session_id", "")
    top = hookkit.root(ev)
    st = hookkit.load(top, "keel/state.json")
    st["sid"] = sid or st.get("sid", "")
    ss = st.setdefault("sessions", {}).setdefault(sid, {"blocks": 0, "last": "", "nudged": False})
    recs = journal(top) if name != "PostToolUse" else []     # the busiest hook only appends: it never reads the log
    reply = None
    if name == "SessionStart":
        append(top, kind="session", sid=sid, source=ev.get("source", ""))
        own = sid if ev.get("source", "startup") in ("startup", "resume") else "~"   # after /clear or compaction: all words
        reply = hookkit.context(name, register(recs, own))
    elif name == "UserPromptSubmit":
        text = hookkit.prompt(ev).strip()
        if len(text) >= 3 and not text.startswith("/"):
            rec = append(top, kind="ask", n=fresh_number(recs), sid=sid, text=text[:20000])
            hits = overrides(hookkit.own_words(text), owner_words(recs))
            if hits:
                reply = hookkit.context(name, "KEEL CONFLICT CHECK: these new owner words may replace earlier ones. The NEW "
                                              "words win; name the earlier rule that changed and keep the rest of it:\n"
                                        + "\n".join(f"- new: \"{s[:300]}\"\n  earlier #{n}: \"{o[:300]}\"" for s, n, o, _ in hits)
                                        + f"\n(this ask is kept as #{rec['n']})")
    elif name == "PostToolUse":
        tool, ti = ev.get("tool_name", ""), ev.get("tool_input") or {}
        if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            path = ti.get("file_path") or ti.get("notebook_path") or ""
            try:
                path = Path(path).resolve().relative_to(top.resolve()).as_posix()
            except (ValueError, OSError):
                pass
            if path:
                append(top, kind="edit", sid=sid, path=path)
        elif tool == "Bash":
            cmd = ti.get("command", "")
            if CHECK.search(cmd) and "keel.py" not in cmd:
                resp = ev.get("tool_response")
                out = (resp.get("stdout") or "") + "\n" + (resp.get("stderr") or "") if isinstance(resp, dict) else str(resp or "")
                append(top, kind="check", sid=sid, cmd=cmd, failed=bool(FAILED.search(out)), tail=out.strip()[-400:])
    elif name == "Stop":
        due = owed(recs, sid)
        mine = [x for x in recs if x.get("sid") == sid]
        if due:
            key = json.dumps(sorted(n for n, _ in due))
            ss["blocks"] = ss["blocks"] + 1 if ss["last"] == key else 1
            ss["last"] = key
            if ss["blocks"] <= MAX_BLOCKS:
                reply = hookkit.block("KEEL: obligations are still open:\n" + "\n".join(f"  #{n} {o['text'][:300]}" for n, o in due)
                                      + f"\nDo them now, run the tests, then `{KEEL} done N \"what shows it\"` for each. Only "
                                        f"if the owner gave one to a later session: `{KEEL} defer N \"why\"` (it stays open for "
                                        f"that session). Only if the owner cancelled one: `{KEEL} drop N \"why\"`.")
        elif (any(x.get("kind") == "edit" for x in mine) and not ss["nudged"]
              and not any(x.get("kind") in ("todo", "done", "defer", "drop", "note") for x in mine)):
            ss["nudged"] = True
            reply = hookkit.block("KEEL, once: a later session will not see this conversation. Each part of the owner's "
                                  f"asks that is not finished, or was given to a later session: `{KEEL} todo --later "
                                  f"\"<the change, precisely>\"`. A decision it needs: `{KEEL} note \"...\"`. If "
                                  f"everything asked is done and checked: `{KEEL} note \"done: <what>\"`, then stop.")
    hookkit.save(top, "keel/state.json", st)
    return reply


# ---------- the command line ----------

def command_line(argv: list) -> int:
    top = hookkit.root({})
    recs = journal(top)
    sid = hookkit.load(top, "keel/state.json").get("sid", "")
    verb, rest = (argv[0], argv[1:]) if argv else ("register", [])
    if verb == "todo":
        later = "--later" in rest
        text = " ".join(a for a in rest if a != "--later").strip()
        if not text:
            print("usage: keel.py todo [--later] TEXT")
            return 2
        rec = append(top, kind="todo", n=fresh_number(recs), sid=sid, later=later, text=text)
        print(f"kept #{rec['n']}" + (" for a later session" if later else ""))
        return 0
    if verb in ("done", "defer", "drop"):
        ref = int(rest[0].lstrip("#")) if rest and rest[0].lstrip("#").isdigit() else None
        if ref not in obligations(recs):
            print(f"no obligation #{ref}; open: " + ", ".join(f"#{n}" for n, o in obligations(recs).items() if o["status"] == "open"))
            return 1
        append(top, kind=verb, n=fresh_number(recs), sid=sid, ref=ref, text=" ".join(rest[1:]))
        print(f"#{ref} {verb}")
        return 0
    if verb == "note":
        text = " ".join(rest).strip()
        if not text:
            print("usage: keel.py note TEXT")
            return 2
        print(f"kept #{append(top, kind='note', n=fresh_number(recs), sid=sid, text=text)['n']}")
        return 0
    if verb == "show":
        hit = next((x for x in recs if rest and str(x.get("n")) == rest[0].lstrip("#")), None)
        print(hit.get("text", json.dumps(hit)) if hit else "not found")
        return 0 if hit else 1
    if verb == "list":
        for n, o in obligations(recs).items():
            print(f"#{n} [{o['status']}{', later' if o['later'] else ''}] {o['text']}" + (f" -- {o['note']}" if o["note"] else ""))
        return 0
    if verb == "find":
        want = salient(" ".join(rest))
        hits = sorted(((len(want & salient(x.get("text", ""))), i, x) for i, x in enumerate(recs) if x.get("text")), key=lambda h: -h[0])
        for score, _, x in hits[:8]:
            if score:
                print(f"#{x.get('n')} {x['kind']} {x['t'][:16]}: {x['text'][:240]}")
        return 0
    if verb == "register":
        print(register(recs, sid))
        return 0
    print(__doc__)
    return 0 if verb in ("help", "-h", "--help") else 2


# ---------- selftest ----------

def selftest() -> int:
    import subprocess
    import tempfile
    me = Path(__file__).resolve()

    def fire(r, ev):
        p = subprocess.run([sys.executable, "-S", "-B", str(me)], input=json.dumps({"cwd": str(r), **ev}),
                           capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(r)})
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout) if p.stdout.strip() else {}

    def say(r, *a):
        return subprocess.run([sys.executable, "-S", "-B", str(me), *a], capture_output=True, text=True, cwd=r,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": str(r)}).stdout

    def ctx(out):
        return out.get("hookSpecificOutput", {}).get("additionalContext", "")

    with tempfile.TemporaryDirectory() as t:
        r = Path(t)
        subprocess.run(["git", "init", "-q", str(r)], check=True)
        # session 1: an empty start is the usage line only; the ask is kept word for word; edit + nothing kept: one nudge
        assert ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s1", "source": "startup"})).startswith("KEEL:")
        ask1 = "R4. CSV export: the separator is a semicolon. Amounts are written with a decimal dot like 12.34 in every column."
        assert fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s1", "prompt": ask1}) == {}
        fire(r, {"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Edit",
                 "tool_input": {"file_path": str(r / "tally" / "csv.py")}})
        fire(r, {"hook_event_name": "PostToolUse", "session_id": "s1", "tool_name": "Bash",
                 "tool_input": {"command": "python -m unittest discover"}, "tool_response": {"stdout": "", "stderr": "FAILED (failures=1)"}})
        stop = fire(r, {"hook_event_name": "Stop", "session_id": "s1"})
        assert stop.get("decision") == "block" and "todo --later" in stop["reason"], stop
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s1", "stop_hook_active": True}) == {}       # once only
        assert "later session" in say(r, "todo", "--later", "change 4: old_total warns")
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s1"}) == {}       # its own 'later' item does not hold it
        # session 2: the register carries the owner's words, the obligation, the edit and the failed check
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s2", "source": "startup"}))
        for want in ("decimal dot like 12.34", "#2 change 4", "tally/csv.py", "FAILED"):
            assert want in reg, (want, reg)
        # an overriding ask is set beside the earlier clause it replaces
        c = ctx(fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s2", "prompt":
                         "One change: amounts in the CSV export are written with a decimal comma like 12,34 instead; the separator stays a semicolon."}))
        assert "CONFLICT" in c and "earlier #1" in c, c
        assert fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s2", "prompt": "please run the linter on src"}) == {}
        selfc = ctx(fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s2",
                             "prompt": "context /data system I should say, not all data has to be used as context."}))
        assert "CONFLICT" in selfc and "linter" in selfc, selfc      # paired with the newest earlier ask
        # an inherited obligation holds a stop at most MAX_BLOCKS times with no progress, then lets go
        for _ in range(MAX_BLOCKS):
            assert fire(r, {"hook_event_name": "Stop", "session_id": "s2"}).get("decision") == "block"
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s2"}) == {}
        assert "#2 defer" in say(r, "defer", "2", "owner: change 3 only this session")   # handed on, not closed
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s2"}) == {}
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s3", "source": "startup"}))
        assert "#2 change 4" in reg.split("OPEN OBLIGATIONS")[1] and "handed on" in reg, reg
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s3"}).get("decision") == "block"
        assert "#2 done" in say(r, "done", "2", "tests pass")
        assert fire(r, {"hook_event_name": "Stop", "session_id": "s3"}) == {}
        # after a compaction the session's own words come back too
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s2", "source": "compact"}))
        assert "decimal comma" in reg and "CLOSED: #2 done" in reg, reg
        # the budget: old words past it become pointers, the newest stay whole
        for i in range(30):
            fire(r, {"hook_event_name": "UserPromptSubmit", "session_id": "s4", "prompt": f"filler ask {i} " + "x" * 600})
        reg = ctx(fire(r, {"hook_event_name": "SessionStart", "session_id": "s5", "source": "startup"}))
        assert "show 1]" in reg and ("filler ask 29 " + "x" * 50) in reg and len(reg) < ASK_BUDGET + 3000, len(reg)
        assert "decimal dot" in say(r, "show", "1") and "#1 ask" in say(r, "find", "decimal", "dot")
        assert append(r, kind="note", text="one\u2028two")["text"] == journal(r)[-1].get("text")      # a line break inside a text loses no row
        assert not subprocess.run(["git", "-C", str(r), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    print("keel selftest OK")
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 1:
        sys.exit(command_line(sys.argv[1:]))
    if sys.stdin is None or sys.stdin.isatty():
        sys.exit(command_line([]))
    hookkit.run(answer)
