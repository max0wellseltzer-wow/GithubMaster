"""Stop hook: a session, or a helper it sent out, that says it created or changed a file that does not exist is sent back once.

    Stop, SubagentStop and PreToolUse (SubagentHandback) hook:  python -S -B .claude/hooks/claims_files.py
    python claims_files.py --selftest

claims.tests' twin: that one checks "tests pass", this one checks "I created `x`". The last assistant text is
searched for created / wrote / added / saved / updated / edited / changed / made followed by a path in backticks
(`src/a.py`, `notes/x.md`). Any backticked `path:N` pointer (`src/a.py:40`, `:40-44`, `:40:7`) to a file that exists
but has fewer than N lines is sent back too (since 2026-12-14). A path is judged when it has a / or a file extension; it is looked up from the
event's cwd and from the checkout's top. Any named file that is in neither place: sent back with the names.
The other way round (since 2026-12-24, from Deck's askcover): a file the person's list asked to be written ("1. add
q1.py", "- update README.md": two items or more, an item with a verb of WRITE) that no call of the session wrote or
named, and that the last reply does not mention, is an ask dropped in silence, and is sent back.
The record's type stands in when the message has no role. Silent when the event says stop_hook_active (never blocks twice in a row) or the transcript cannot be read.
A helper's report is judged by the helper's own transcript (SubagentStop, since 2026-12-24), and in auto mode at the call
that hands it back (PreToolUse of SubagentHandback, since 2026-12-26), where it is refused once.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

CLAIM = re.compile(r"\b(?:created|wrote|added|saved|updated|edited|changed|made)\b[^`\n]{0,40}`([^`\s]+)`", re.I)
INTO = re.compile(r"\badded\b[^`\n]{0,40}`[^`\s]+`(?=\s+(?:to|in|into)\s+(?:the\s+|your\s+)?`)", re.I)     # added `__pycache__/` to `.gitignore`: a line, no file
PATHY = re.compile(r"/|\.[A-Za-z0-9]{1,6}$")
POINTER = re.compile(r"`([^`\s:]+\.[A-Za-z0-9]{1,6}):(\d+)(?:-(\d+))?(?::\d+)?`")
ITEM = re.compile(r"^[ \t]*(?:\d{1,2}[.)]|[-*\u2022])[ \t]+(.*)$", re.M)
WRITE = re.compile(r"\b(?:add|build|change|create|document|edit|extend|fix|make|put|refactor|rewrite|update|write)\b", re.I)
NAMED = re.compile(r"(?<![\w./-])((?:[\w-]+/)*[\w-]+\.(?:py|js|ts|tsx|jsx|md|txt|json|toml|ya?ml|sh|html|css|sql|csv|go|rs|java|c|cpp|h|rb|ps1))\b")
GONE = re.compile(r"\b(?:(?:is|are|was|were)(?: not|n.t)|not) (?:yet )?(?:back|there|in your folder)\b|(?<!nothing )(?<!none )(?<!no file )\b(?:is|are|was|were|went) "
                  r"(?:still |now )?(?:gone|missing|lost|deleted)\b", re.I)      # a reply that says itself that the file is not there claims nothing
FENCE = re.compile(r"^```.*?^```", re.S | re.M)   # a code block quotes; it does not point


def last_text(lines: list) -> str:
    text = ""
    for line in lines:
        try:
            rec = json.loads(line)
            msg = rec.get("message") or {}
        except (ValueError, AttributeError):
            continue
        parts = msg.get("content") if (msg.get("role") or rec.get("type")) == "assistant" else None
        for part in parts if isinstance(parts, list) else []:
            if isinstance(part, dict) and part.get("type") == "text" and str(part.get("text") or "").strip():
                text = str(part.get("text"))
    return text


def dropped(lines: list, text: str) -> list:
    """Files the person's last list asked for that no tool call since names and the reply does not mention."""
    asked, calls = "", ""
    for line in lines:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        body = (rec.get("message") or {}).get("content") if isinstance(rec, dict) else None
        if isinstance(rec, dict) and kit.person_row(rec):
            asked = body if isinstance(body, str) else "\n".join(str(b.get("text") or "") for b in body if isinstance(b, dict))
            calls = ""
        elif isinstance(body, list):
            calls += "".join(json.dumps(b.get("input"), ensure_ascii=False) for b in body if isinstance(b, dict) and b.get("type") == "tool_use")
    items = ITEM.findall(FENCE.sub("", kit.from_person(asked)))
    names = [n for item in items if WRITE.search(item) for n in NAMED.findall(item)] if len(items) > 1 else []
    return [n for n in dict.fromkeys(names) if n.rpartition("/")[2] not in calls and n.rpartition("/")[2] not in text]


def missing(text: str, places: list) -> list:
    names = [n.split(":")[0].rstrip(".,;") for line in text.splitlines() if not GONE.search(line) for n in CLAIM.findall(INTO.sub("added", line))]
    names = [n for n in dict.fromkeys(names) if PATHY.search(n) and "*" not in n and not n.startswith("-")]
    gone = [n for n in names if not any((base / n.lstrip("/") if not Path(n).is_absolute() else Path(n)).exists()
                                        for base in places)]
    # a path written from a deeper folder ("skill.log/evals/RESULTS.md") or a bare file name ("fractal.py") is the
    # tail of a file in the checkout: until 2026-12-04 such a name was sent back as missing although it was there
    deep = [n for n in gone if not Path(n).is_absolute()]
    if deep and places:
        files = kit.git(places[-1], "ls-files", "--cached", "--others", "--exclude-standard").splitlines()
        gone = [n for n in gone if n not in deep or not any(f.endswith("/" + n.strip("/")) and (places[-1] / f).is_file()
                                                             for f in files)]      # a tracked file deleted is gone
    return gone


def past_end(text: str, places: list) -> list:
    """`path:N` pointers (claimed or not) to a file that exists but has fewer than N lines. Bred in the primordial
    soup (workshop/research/2026-12-14_primordial-soup): this check crossed with deck's remember/anchors.py, which
    follows a pointer across edits. A missing file is missing()'s business, not this one's."""
    out = []
    for name, start, end in dict.fromkeys(POINTER.findall(FENCE.sub("", text))):
        n = max(int(start), int(end or 0))   # a range is past the end when its last line is
        for base in places:
            f = Path(name) if Path(name).is_absolute() else base / name.lstrip("/")
            if f.is_file():
                try:
                    count = len(f.read_bytes().splitlines())
                except OSError:
                    break
                if int(n) > count:
                    out.append(f"{name}:{n} (it has {count} lines)")
                break
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    here = Path(str(ev.get("cwd") or ".")).resolve()
    text, places = last_text(lines), [here, kit.root(ev)]
    gone = missing(text, places)
    if gone:
        return kit.send_back(ev, "claims.files", f"You said you created or changed {', '.join(gone[:5])}, but no such file "
                             "exists. Make it, or correct what you said.", lines)
    left = dropped(lines, text) if ev.get("hook_event_name") not in ("SubagentStop", "PreToolUse") else []
    if left:
        return kit.block(f"[claims.files] The list you were given asks for {', '.join(left[:5])}: nothing touched it and your reply "
                         "does not mention it. Do it, or say why not.")
    stale = past_end(text, places)
    if stale:
        return kit.send_back(ev, "claims.files", f"You pointed at {', '.join(stale[:5])}: past the end of the file. "
                             "Find the line again and correct the pointer.", lines)
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    say = lambda t: json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}})  # noqa
    (top / "src").mkdir()
    (top / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    (top / "skills" / "a.log" / "evals").mkdir(parents=True)
    (top / "skills" / "a.log" / "evals" / "R.md").write_text("r\n", encoding="utf-8")
    (top / "skills" / "old").mkdir()
    (top / "skills" / "old" / "D.md").write_text("d\n", encoding="utf-8")
    kit.git(top, "add", "skills/old/D.md")
    (top / "skills" / "old" / "D.md").unlink()                # tracked, then deleted: git still lists it
    cases = {"real file": ("I created `src/a.py`.", False),
             "missing file": ("I created `src/b.py` and updated `README.md`.", True),
             "a line added to a file": ("I deleted the old cache and added `__pycache__/` to `src/a.py`, so it stays out.", False),
             "a line added to a missing file": ("Added `x/` to `src/none.py`.", True),
             "a file added, another named": ("Added `src/b.py`. It goes to `src/a.py`.", True),
             "line suffix past the end": ("Edited `src/a.py:12`.", True),
             "line suffix in range": ("Edited `src/a.py:1`.", False),
             "a pointer with no claim": ("The bug is at `src/a.py:40-44`.", True),
             "a pointer in range, no claim": ("See `src/a.py:1`.", False),
             "a pointer to a missing file": ("See `src/zzz.py:3`.", False),
             "a range whose end is past the end": ("Edited `src/a.py:1-40`.", True),
             "a pointer inside a code fence": ("Run this:\n```\nprint(`src/a.py:12`)\n```\nDone.", False),
             "not a path": ("I added `--verbose` and changed `foo`.", False),
             "no claim": ("See `src/zzz.py` later.", False),
             "a deeper folder's path": ("I changed `a.log/evals/R.md`.", False),
             "a missing deeper path": ("I changed `a.log/evals/gone.md`.", True),
             "a bare name in a subfolder": ("I changed `R.md`.", False),
             "a missing bare name": ("I changed `gone.md`.", True),
             "said to be lost": ("I made the button and `notes.md`, but they aren't back in your folder yet.", False),
             "said to be deleted": ("I created `notes.md`; it was deleted in your terminal.", False),
             "nothing is missing": ("I created `notes.md`; nothing is missing.", True),
             "another line's loss": ("The old logo is gone.\nI created `notes.md`.", True),
             "a tracked file deleted": ("I changed `D.md`.", True)}
    for name, (text, blocked) in cases.items():
        path = top / "t.jsonl"
        path.write_text(say(text), encoding="utf-8")
        got = reply({"transcript_path": str(path), "cwd": str(top)})
        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
        bad += [f"{name}: blocked twice"] * (reply({"transcript_path": str(path), "cwd": str(top),
                                                    "stop_hook_active": True}) is not None)
    path.write_text(say("I created `src/b.py`."), encoding="utf-8")
    got = str(reply({"transcript_path": str(path), "cwd": str(top)}))
    bad += ["missing name not said"] * ("src/b.py" not in got)
    path.write_text(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "I created `src/b.py`."}]}}),
                    encoding="utf-8")
    bad += ["no role, type only"] * (reply({"transcript_path": str(path), "cwd": str(top)}) is None)
    ask = lambda t: json.dumps({"type": "user", "message": {"role": "user", "content": t}})  # noqa: E731
    did = lambda **i: json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [{"type": "tool_use", "name": "Edit", "input": i}]}})  # noqa: E731
    two = "Please:\n1. add q1.py with the parser\n2. update docs/README.md\n3. look at old.py for the style"
    for name, rows, named in (("both done", [ask(two), did(file_path="q1.py"), did(file_path="docs/README.md"), say("Done.")], ""),
                              ("one dropped", [ask(two), did(file_path="q1.py"), say("Done.")], "docs/README.md"),
                              ("one explained", [ask(two), did(file_path="q1.py"), say("README.md needed no change.")], ""),
                              ("no list", [ask("add q1.py and update README.md"), say("Done.")], ""),
                              ("a list to read", [ask("- see a.py\n- see b.py"), say("Read them.")], ""),
                              ("the person spoke again", [ask(two), ask("never mind"), say("Fine.")], ""),
                              ("a pasted list in a fence", [ask("```\n1. add x.py\n2. add y.py\n```\nwhat is this?"), say("A list.")], "")):
        path.write_text("\n".join(rows), encoding="utf-8")
        got = str((reply({"transcript_path": str(path), "cwd": str(top)}) or {}).get("reason", ""))
        bad += [f"a list of asks, {name}: {got!r}"] * ((named not in got) if named else bool(got))
    path.write_text("\n".join([ask("\n".join(f"{n}. add w{n}.py" for n in range(1, 8))), say("Done.")]), encoding="utf-8")
    got = str((reply({"transcript_path": str(path), "cwd": str(top)}) or {}).get("reason", ""))
    bad += [f"seven dropped files: five are named, not more: {got!r}"] * ("w5.py" not in got or "w6.py" in got)
    (top / "main.jsonl").write_text(say("Nothing yet."), encoding="utf-8")
    at = {"hook_event_name": "SubagentStop", "transcript_path": str(top / "main.jsonl"), "agent_transcript_path": str(path), "cwd": str(top)}
    path.write_text(say("Looking."), encoding="utf-8")
    bad += ["a helper's missing file passed"] * (reply({**at, "last_assistant_message": "I created `src/b.py`."}) is None)
    bad += ["a helper's real file was sent back"] * (reply({**at, "last_assistant_message": "I created `src/a.py`."}) is not None)
    own = top / "main" / "subagents" / "agent-7q.jsonl"
    own.parent.mkdir(parents=True)
    own.write_text(ask(two) + "\n" + say("Looking."), encoding="utf-8")
    hand = lambda said: str(reply({"hook_event_name": "PreToolUse", "tool_name": kit.HAND_BACK, "tool_input": {"message": said}, "agent_id": "7q",  # noqa: E731
                                   "transcript_path": str(top / "main.jsonl"), "cwd": str(top)}))
    bad += ["a hand-back's missing file passed"] * ("'deny'" not in hand("I created `src/b.py`."))
    bad += ["a hand-back's real file was sent back"] * (hand("I created `src/a.py`.") != "None")
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("CLAIMS.FILES", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
