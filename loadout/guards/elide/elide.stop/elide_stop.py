"""Refuses an edit that writes "... existing code ..." in place of the code itself.

    PreToolUse hook (Write, Edit, MultiEdit, NotebookEdit):  python -S -B .claude/hooks/elide_stop.py
    python elide_stop.py --selftest

A model that means "leave that part as it is" and writes it as a comment has deleted that part: the editor puts the comment
in the file. cut.ask speaks only when 40 or more lines go, so a 30-line function replaced by `# ... existing code ...`
passed every guard here (2026-12 study). Refused: an added line that is a comment, or a bare or bracketed remark, and says
that something was left out ("rest of the code ...", "... existing imports ...", "// previous methods remain unchanged").
Only lines the old text did not have are judged, so a file that already holds such a line can be edited. Prose files
(.md, .txt, .rst, .adoc, .diff, .patch, .log) are left alone: leaving things out is normal there. The first try is
refused; the same line sent again is put to the person. Not seen: a file written by a shell command; a remark in another
language; code left out with no remark at all. The omission list grew from Gemini CLI's omissionPlaceholderDetector.ts
(Apache-2.0), which reads only `//`, and refuses once and then asks like cut.ask.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, PROSE = "elide_stop.json", (".md", ".mdx", ".txt", ".rst", ".adoc", ".diff", ".patch", ".log")
OPEN = re.compile(r"^(?://+|#+|/\*+|\*+|<!--+|\{\s*/\*+|--+|;+|%+)\s*")
CLOSE = re.compile(r"\s*(?:\*+/\s*\}?|--+>)$")
THING = (r"(?:code|functions?|methods?|imports?|logic|implementation|content|class(?:es)?|propert(?:y|ies)|fields?|handlers?|tests?|cases?|"
         r"styles?|routes?|settings|attributes|dependencies|parameters|assignments|dataclasses|models|setup|handling|logic|logging|update|check|config(?:uration)?|lines?|definitions?|components?|entries|body|file|elements?|items)")
STAYS = r"(?:(?:(?:remains?|stays?|is|are|goes|kept)(?: the)? )?(?:same|unchanged|omitted|here|as is|as before|same as before|above|below)\b.{0,20})"
REST = rf"(?:the |all )?(?:rest|remainder) of (?:the |your |this )?(?:[\w-]+ ){{0,2}}?{THING}(?: {STAYS})?"
OLD = rf"(?:the |all |keep (?:the )?|other )?(?:existing|unchanged|previous|remaining|original|other) (?:[\w-]+ ){{0,2}}?{THING}(?: {STAYS})?"
SAME = rf"(?:{THING}|everything(?: else)?)(?: [\w-]+)? (?:remains?|stays?|is|are) (?:unchanged|the same|as before)"
MORE = rf"(?:\d+ )?(?:other|more|remaining) (?:[\w-]+ )?(?:{THING}|props|dependencies|parameters|files|directories|attributes|configurations)"
DOTTED = re.compile(rf"^(?:{REST}|(?:the |all )?(?:rest|remainder) of(?: [\w-]+){{1,4}}|{OLD}|{SAME}|{MORE}|(?:rest|remainder)(?: {STAYS})?|unchanged|same as (?:before|above))$", re.I)
PLAIN = re.compile(rf"^(?:{REST.replace(f'(?: {STAYS})?', f' {STAYS}')}|{SAME}|"
                   rf"{OLD.replace(f'(?: {STAYS})?', ' (?:(?:remains?|stays?)(?: the same| unchanged| as before)?|unchanged|omitted|goes here)')})$", re.I)
DOTS = re.compile(r"\.{3,}|…")
HINT = re.compile(r"\.\.\.|…|unchanged|remain|stay|same|as before|omitted|goes here|kept", re.I)


def omitted(line: str) -> str:
    """The line in one spelling when it stands for code that is not there; "" for a line that is what it says."""
    if len(line) > 200 or not HINT.search(line):                        # cheap first: nearly every line says none of these
        return ""
    body = line.strip()
    marked = OPEN.match(body)
    body = CLOSE.sub("", body[marked.end():] if marked else body).strip()
    bracketed = body[:1] + body[-1:] in ("()", "[]")
    if bracketed:
        body = body[1:-1].strip()
    dots = DOTS.search(body)
    if not (marked or bracketed or dots and dots.start() == 0):       # a bare line of code or a string is not a remark
        return ""
    said = " ".join(DOTS.sub(" ", body).split()).rstrip(" .,:;").lower()
    if dots and said[:1] == "(" and said[-1:] == ")":                 # "... (existing code) ..."
        bracketed, said = True, said[1:-1].strip()
    if len(said) > 70 or "(" in said or "=" in said or said in ("rest", "remainder") and not (marked or bracketed):     # `...rest,` spreads
        return ""
    return said if said and (DOTTED if dots else PLAIN).match(said) else ""


def added(old: str, new: str) -> list:
    """The lines of `new` that leave code out and that `old` did not hold as often."""
    had = Counter(filter(None, map(omitted, old.splitlines())))
    out = []
    for line in new.splitlines():
        said = omitted(line)
        if said:
            if had[said]:
                had[said] -= 1
            else:
                out.append(line.strip()[:120])
    return out


def pairs(tool: str, ask: dict, cwd: str) -> tuple:
    """(file, [(old text, new text)]) of one call."""
    name = str(ask.get("file_path") or ask.get("notebook_path") or "")
    if tool == "NotebookEdit":
        return name, [("", str(ask.get("new_source") or ""))]
    if tool == "Write":
        new = str(ask.get("content") or "")
        if not any(map(omitted, new.splitlines())):
            return name, []
        path = Path(cwd or ".") / name
        try:
            return name, [(path.read_text(encoding="utf-8", errors="replace") if path.is_file() else "", new)]
        except OSError:
            return name, []
    edits = ask.get("edits") if tool == "MultiEdit" else [ask]
    return name, [(str(e.get("old_string") or ""), str(e.get("new_string") or "")) for e in edits or [] if isinstance(e, dict)]


def reply(ev: dict) -> dict | None:
    tool, ask = str(ev.get("tool_name") or ""), ev.get("tool_input")
    if tool not in kit.EDIT_TOOLS or not isinstance(ask, dict):
        return None
    name, both = pairs(tool, ask, str(ev.get("cwd") or ""))
    if name.lower().endswith(PROSE):
        return None
    found = [line for old, new in both for line in added(old, new)]
    if not found:
        return None
    why = (f"[elide.stop] {name or 'This edit'} would hold `{found[0]}` where code belongs: the file gets the remark, not the code "
           "it stands for. Write every line out, or make old_string only the lines that change.")
    top, sid, key = kit.root(ev), str(ev.get("session_id") or ""), f"{name}|{found[0]}"
    seen = kit.load(top, STATE, {})
    mine = seen.get(sid) if isinstance(seen.get(sid), list) else []
    if key in mine:
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason":
                why + " Sent a second time: allow it only if that line is meant to be in the file."}}
    kit.save(top, STATE, {**dict(list(seen.items())[-20:]), sid: [*mine, key][-50:]})
    return kit.deny(why)


LEFT_OUT = ("# ... (existing code) ...", "// ...20 more properties", "# ... (rest of __init__) ...", "# ... (same as before)", "# ... existing code ...", "// ... existing code ...", "// rest of the code remains the same", "# rest of code ...",
            "/* ... other methods ... */", "// ... rest of the function", "<!-- existing content unchanged -->", "(unchanged code ...)",
            "-- remaining fields stay the same", "{/* ...previous handlers... */}", "... rest of methods ...", "  # … existing imports …")
SAID = ("...rest,", "...rest", "# ... deploy happens ...", "# ... run tests ...", "# Check the existing code before adding more", "x = load(...)  # existing code", "def f(x: int = ...) -> None: ...",
        "...args,", "# existing config is read from disk, then merged", "print('... rest of code ...')", "    ...",
        "// other cases are handled by the caller...", "# Loading the existing settings...", "const s = 'unchanged'",
        "# the rest of the file is read lazily", "// TODO: handle remaining cases")


def selftest() -> int:
    bad = [f"let by: {t}" for t in LEFT_OUT if not omitted(t)] + [f"stopped: {t}" for t in SAID if omitted(t)]
    top = kit.sandbox()
    body = "def f():\n" + "".join(f"    a{i} = {i}\n" for i in range(30))
    (top / "m.py").write_text(body, encoding="utf-8")
    how = lambda tool, **ask: (reply({"tool_name": tool, "tool_input": ask, "cwd": str(top), "session_id": "s"}) or {}).get(  # noqa: E731
        "hookSpecificOutput", {}).get("permissionDecision")
    short = "def f():\n    # ... existing code ...\n"
    for want, tool, ask in (("deny", "Edit", {"file_path": "m.py", "old_string": body, "new_string": short}),
                            ("ask", "Edit", {"file_path": "m.py", "old_string": body, "new_string": short}),
                            ("deny", "Write", {"file_path": "m.py", "content": "# rest of the code ...\ndef g():\n    pass\n"}),
                            ("deny", "MultiEdit", {"file_path": "n.js", "edits": [{"old_string": "a", "new_string": "// ... rest of the code"}]}),
                            ("deny", "NotebookEdit", {"notebook_path": "n.ipynb", "new_source": "# ... previous cells code ..."}),
                            (None, "Edit", {"file_path": "m.py", "old_string": short, "new_string": short + "    b = 1\n"}),
                            (None, "Write", {"file_path": "notes.md", "content": "# ... existing code ..."}),
                            (None, "Write", {"file_path": "ok.py", "content": body}),
                            (None, "Bash", {"command": "echo '# ... existing code ...'"})):
        got = how(tool, **ask)
        bad += [f"{tool} {ask.get('file_path')}: {got}, not {want}"] * (got != want)
    print("\n".join(bad) or "elide.stop OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
