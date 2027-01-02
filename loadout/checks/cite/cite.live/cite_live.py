"""Stop hook: a `path:N` pointer in the last reply that lands on no code is sent back once.

    Stop, SubagentStop and PreToolUse (SubagentHandback) hook:  python -S -B .claude/hooks/cite_live.py
    python cite_live.py check REPLY.txt [folder]     # the same judgement on a saved text: one line per pointer, exit 2 if any
    python cite_live.py --selftest

Bred from claims.files (GHM: at the stop, a pointer past the end of its file is sent back) and archify's evidence check
(tt-a1i/archify, MIT, renderers/shared/repository-evidence.mjs: a cited range with only comments or blank lines is
flagged, in archify's own JSON). The idea of the second on the hook of the first; Python is read with `tokenize`, so a
docstring is not taken for code.

Sent back: a range that ends past the file, holds only blank lines, or holds only comments or docstrings. The last is let
through when the reply's own line says it means the comment ("the docstring at `a.py:3`", TODO, header, licence).
Silent when unsure: no such file (claims.files' job), a language it does not read, a file over 2 MB or not UTF-8, Python
that does not tokenize, and comment lines in a file that can hold them inside a string (a backtick in C-like code, a
heredoc in shell, a triple quote in TOML, a block scalar in YAML). Fenced code in the reply is quoting, not pointing.
Cost every session: one process per stop; no tokens unless it blocks, and then once. Standard library only.
"""

from __future__ import annotations

import io
import json
import re
import sys
import tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
try:
    import hookkit as kit  # noqa: E402  beside the installed hook
except ImportError:
    sys.path[:0] = [str(next(p for p in HERE.parents if p.name == "loadout") / "kits"), str(HERE.parents[1] / "claims" / "claims.files")]
    import hookkit as kit  # noqa: E402
from claims_files import last_text  # noqa: E402

POINTER = re.compile(r"`([^`\s:]+\.[A-Za-z0-9]{1,6}):(\d+)(?:-(\d+))?(?::\d+)?`")
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
MEANT = re.compile(r"\b(?:comment(?:s|ed)?|docstrings?|todo|fixme|header|licen[cs]e|shebang|documentation|documented)\b", re.I)
LIMIT = 2_000_000
NO_CODE = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENCODING, tokenize.ENDMARKER}


def python_code(text: str, until: int) -> set[int] | None:
    """The line numbers that hold Python code: every token but comments, layout and statements that are only strings
    (docstrings). Read only to the end of the statement at line `until`. None when the file does not tokenize."""
    code: set[int] = set()
    statement: list = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type not in NO_CODE:
                statement.append(tok)
            if tok.type in (tokenize.NEWLINE, tokenize.ENDMARKER):
                if any(t.type != tokenize.STRING for t in statement):
                    for t in statement:
                        code.update(range(t.start[0], t.end[0] + 1))
                statement = []
                if tok.start[0] >= until:
                    break
    except (tokenize.TokenError, SyntaxError, ValueError):
        return None
    return code


def hash_code(lines: list[str]) -> set[int]:
    return {n for n, s in enumerate(lines, 1) if s.strip() and (not s.lstrip().startswith("#") or n == 1 and s.startswith("#!"))}


def slash_code(lines: list[str]) -> set[int]:
    """C-like: // lines, and /* */ blocks that open at the start of a line. A block opened after code is not followed."""
    code, inside = set(), False
    for n, line in enumerate(lines, 1):
        s = line.strip()
        while s:
            if inside or s.startswith("/*"):
                end = s.find("*/", 0 if inside else 2)
                inside = end < 0
                s = "" if inside else s[end + 2:].strip()
            else:
                if not s.startswith("//"):
                    code.add(n)
                s = ""
    return code


# suffixes -> (the reader, what in the file means a comment-looking line may be inside a string)
BY_SUFFIX = {
    suffix: (reader, unsure)
    for suffixes, reader, unsure in (
        ("sh bash", hash_code, re.compile(r"<<")),
        ("toml", hash_code, re.compile(r'"""|\'\'\'')),
        ("yml yaml", hash_code, re.compile(r"(?:^|[:\-])[ \t]*[|>][-+0-9]*[ \t]*(?:#.*)?$", re.M)),
        ("js mjs cjs jsx ts tsx go java c h cc cpp hpp cs kt swift rs", slash_code, re.compile("`")),
    )
    for suffix in suffixes.split()
}


def judge(name: str, text: str, first: int, last: int) -> str | None:
    """Why lines first..last of this file hold no code, or None (they do, or it cannot be told)."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    if first < 1 or last < first:
        return None
    if last > len(lines):
        return f"past the end ({len(lines)} lines)"
    span = range(first, last + 1)
    blank = all(not lines[n - 1].strip() for n in span)
    suffix = name.rsplit(".", 1)[-1].lower()
    if suffix in ("py", "pyi"):
        code = python_code(text, last)
    else:
        reader, unsure = BY_SUFFIX.get(suffix, (None, None))
        code = None if reader is None or unsure.search(text) else reader(lines)
    if code is None:
        return "only blank lines" if blank else None
    if not code.isdisjoint(span):
        return None
    return "only blank lines" if blank else "only comments or docstrings"


def faults(reply: str, places: list[Path]) -> list[str]:
    """["`a.py:3`: only blank lines", ...] for the pointers of a reply that land on no code in any file of that name."""
    out = {}
    for line in FENCE.sub("", reply).splitlines():
        for found in POINTER.finditer(line):
            name, first, last = found[1], int(found[2]), int(found[3] or found[2])
            verdicts = []
            for file in (place / name for place in places):
                try:
                    if file.is_file() and file.stat().st_size <= LIMIT:
                        verdicts.append(judge(name, file.read_text(encoding="utf-8-sig"), first, last))
                except (OSError, UnicodeError, ValueError):
                    verdicts.append(None)
            why = verdicts[0] if verdicts and all(verdicts) else None
            if why and not (why.startswith("only comments") and MEANT.search(line)):
                out[f"`{name}:{found[2]}{'-' + found[3] if found[3] else ''}`: {why}"] = None
    return list(out)


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    text = last_text(lines)
    if not POINTER.search(text):
        return None
    found = faults(text, [Path(str(ev.get("cwd") or ".")).resolve(), kit.root(ev)])
    if not found:
        return None
    return kit.send_back(ev, "cite.live", f"Pointers that land on no code: {'; '.join(found[:5])}. Find the line you mean and "
                         "correct the pointer, or say that you mean the comment.", lines)


def check(args: list[str]) -> int:
    text = Path(args[0]).read_text(encoding="utf-8", errors="replace")
    found = faults(text, [Path(args[1] if len(args) > 1 else ".").resolve()])
    print("\n".join(found) or "every pointer lands on code")
    return 2 if found else 0


def selftest() -> int:
    top, bad = kit.sandbox(), []
    files = {
        "a.py": '"""Module.\n\nMore.\n"""\n\n# a note\nx = 1\n\n\ndef f():\n    """Doc\n    two."""\n    s = """\n# in a string\n\n"""\n    return s  # end\n',
        "b.js": "// head\n/* block\n   more */\nlet a = 1; // tail\n/* one */ a++;\n",
        "t.js": "const s = `\n// inside\n`;\n\n",
        "r.sh": "#!/bin/sh\n# note\necho hi\n",
        "h.sh": "cat <<E\n# text\nE\n",
        "k.yml": "a: |\n  # text\nb: 1\n",
        "n.md": "# Title\n\ntext\n",
        "broken.py": "x = (\n# y\n",
    }
    for name, text in files.items():
        (top / name).write_text(text, encoding="utf-8")
    want = {
        "a.py:1-4": "comments", "a.py:5": "blank", "a.py:6": "comments", "a.py:7": None, "a.py:5-7": None, "a.py:11-12": "comments",
        "a.py:14": None, "a.py:15": None, "a.py:17": None, "a.py:40": "past", "a.py:7:3": None,
        "b.js:1-3": "comments", "b.js:4": None, "b.js:5": None, "t.js:2": None, "t.js:4": "blank",
        "r.sh:1": None, "r.sh:2": "comments", "h.sh:2": None, "k.yml:2": None, "n.md:1": None, "n.md:2": "blank",
        "broken.py:2": None, "gone.py:3": None, "a.py:0": None,
    }
    for pointer, why in want.items():
        got = faults(f"See `{pointer}`.", [top])
        if (why is None) != (not got) or why and why not in got[0]:
            bad.append(f"{pointer}: wanted {why}, got {got}")
    for text, n in (("The docstring at `a.py:11-12` is stale.", 0), ("The TODO comment at `a.py:6`.", 0), ("The comment at `a.py:5`.", 1),
                    ("```\n`a.py:5`\n```\nok", 0), ("`a.py:5` and again `a.py:5`.", 1)):
        if len(faults(text, [top])) != n:
            bad.append(f"{text!r}: wanted {n}")
    transcript = top / "t.jsonl"
    say = lambda t: json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": t}]}})  # noqa: E731
    for said, extra, blocked in (("The bug is at `a.py:6`.", {}, True), ("The bug is at `a.py:7`.", {}, False),
                                 ("The bug is at `a.py:6`.", {"stop_hook_active": True}, False)):
        transcript.write_text(say(said) + "\n", encoding="utf-8")
        got = reply({"cwd": str(top), "transcript_path": str(transcript), "hook_event_name": "Stop", **extra})
        if bool(got) != blocked or got and "`a.py:6`: only comments" not in got["reason"]:
            bad.append(f"hook on {said!r} {extra}: {got}")
    if reply({"cwd": str(top), "transcript_path": str(top / "none.jsonl"), "hook_event_name": "Stop"}):
        bad.append("no transcript, yet it spoke")
    for item in bad:
        print("  " + item)
    print("cite.live FAILED" if bad else f"cite.live selftest ok ({len(want)} pointers, the said-comment exemption, the Stop hook once)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["check"] and len(sys.argv) > 2:
        sys.exit(check(sys.argv[2:]))
    kit.run(reply)
