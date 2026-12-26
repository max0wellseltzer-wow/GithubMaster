"""guard.emptybody: refuses sending a pull request, issue or comment body from a file that is missing or empty.

    PreToolUse hook (Bash, PowerShell, Monitor):  python -S -B .claude/hooks/guard_emptybody.py --hook
    python guard_emptybody.py --selftest

Why: 2026-12-18, a session's script failed and left its body file empty; the next call sent it with
`gh api -X PATCH ... -F body=@file` and wiped a pull request's text. Refused: in a gh or curl command, a body or input
file (`-F body=@F`, `--field body=@F`, `--body-file F`, `--input F`, `-d @F`, `--data @F`) that is missing or holds
only spaces, and an empty `--body ""` or `-f body=`. A file the same command writes first is missing when this runs:
write the file in one call, send it in the next. Stdin (`-`) is let through. The line is read with kit.commands, as
guard.forcepush reads it.
Cost every session: 0 at start; one parse per shell command that holds gh or curl.
Measured: not measured.
"""

from __future__ import annotations

import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

FILE_FLAGS = ("--body-file", "--input", "-d", "--data", "--data-binary", "--data-raw")
FIELD_FLAGS = ("-F", "--field", "-f", "--raw-field")
BODY_KEYS = ("body", "description")


def body_files(words: list[str]) -> list[str]:
    """Problems with the bodies one gh or curl command sends: each is "<what>: <why>"."""
    out, prog = [], Path(words[0]).name if words else ""
    pairs = list(zip(words[1:], words[2:] + [""]))
    for flag, value in pairs:
        if "=" in flag and flag.startswith("--"):
            flag, value = flag.split("=", 1)
        if prog == "gh" and flag == "--body" and not value.strip() and words[2:3] != ["create"]:     # a new one has no text to lose
            out.append("--body: it is empty")
        if flag in FIELD_FLAGS and value.split("=", 1)[0] in BODY_KEYS:
            key, given = value.split("=", 1) if "=" in value else (value, "")
            if given.startswith("@"):
                out.append(f"{flag} {value}")
            elif not given.strip():
                out.append(f"{flag} {value}: it is empty")
        elif flag in FILE_FLAGS and (prog == "gh" or value.startswith("@")):
            if flag == "-d" and prog == "gh":
                continue
            out.append(f"{flag} {value}")
        elif prog == "gh" and flag == "-F" and words[1:2] != ["api"]:
            out.append(f"-F {value}")
    return out


def typed_in(command: str, name: str) -> bool:
    """The same line writes the file from text that is in the line (a heredoc, echo or printf), so it is there and not
    empty when it is sent. A file another program is to write is still checked: that program may fail."""
    aim = r"['\"]?" + re.escape(name) + r"['\"]?(?![\w./-])"
    return bool(re.search(r"\b(?:cat|tee)\b[^\n;|&]*" + aim, command) and any(b.strip() for b in kit.heredocs(command)[1])
                or re.search(r"\b(?:echo|printf)\s+(?!['\"]{2}|>)[^\n;|&]*\w[^\n;|&]*>\s*" + aim, command))


def empty_body(command: str, cwd: Path) -> str:
    """Why a gh or curl call in the command would send an empty body, or "" when none would."""
    for words in kit.commands(command, slashes=os.name == "nt"):
        while words[:1] == ["rtk"]:
            words = words[2:] if words[1:2] == ["proxy"] else words[1:]
        if words[:1] == ["cd"] and len(words) > 1:
            cwd = (cwd / os.path.expanduser(words[1])).resolve()
            continue
        words = [re.sub(r"\.exe$", "", words[0].lower()), *words[1:]] if words else words
        if words[:1] not in (["gh"], ["curl"]):
            continue
        for item in body_files(words):
            if ": " in item:
                return item
            name = item.rsplit("@", 1)[-1] if "@" in item else item.split(" ", 1)[1]
            if name in ("-", ""):
                continue
            if typed_in(command, name):
                continue
            path = cwd / os.path.expanduser(name)
            if not path.is_file():
                return f"{item}: {name} is not there"
            if not path.read_text(encoding="utf-8", errors="replace").strip():
                return f"{item}: {name} is empty"
    return ""


def reply(ev: dict) -> dict | None:
    ev = kit.as_bash(ev)
    if ev.get("tool_name") != "Bash":
        return None
    why = empty_body(kit.command(ev), Path(ev.get("cwd") or os.getcwd()))
    if not why:
        return None
    return kit.deny(f"guard.emptybody: {why}. Sending it would blank the text on GitHub. Write the body file in its own "
                    "call, check it holds the text, then send it.")


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        (top / "full.md").write_text("Summary\n")
        (top / "blank.md").write_text("  \n")
        refused = ["gh api -X PATCH repos/o/r/pulls/1 -F body=@blank.md", "gh api repos/o/r/pulls/1 -F body=@gone.md",
                   "gh api repos/o/r/issues/1/comments --field body=@blank.md", "gh pr create --body-file blank.md",
                   "gh api -X PATCH repos/o/r/pulls/1 --input gone.json", "gh api repos/o/r/pulls/1 -f body=",
                   "curl -X PATCH https://api.github.com/x -d @blank.md", "gh pr edit 1 --body ''",
                   "python make.py > b.md && gh api repos/o/r/pulls/1 -F body=@b.md",
                   "gh api repos/o/r/pulls/1 -F body=@/nowhere/x.md", "gh pr create -F blank.md"]
        allowed = ["gh api -X PATCH repos/o/r/pulls/1 -F body=@full.md", "gh api x -F body=@" + shlex.quote(f"{top}/full.md"),
                   "gh api repos/o/r/pulls/1 -f body='real text'", "gh api repos/o/r/pulls -F draft=true",
                   "gh api repos/o/r/pulls/1 --input -", "gh pr create --body-file full.md", "git status",
                   "curl -s https://example.com -d @full.md", "gh api repos/o/r/pulls/1 -F title=@gone.md"]
        bad += kit.refuses(reply, "gh pr create --body-file blank.md", "gh pr create --body-file full.md", tmp)
        refused += kit.disguised("gh pr edit 1 --body-file gone.md") + kit.disguised("curl -X PATCH https://api.github.com/x -d @blank.md")
        allowed += ["cat > new.md <<'E'\nreal text\nE\ngh pr create --body-file new.md", "echo 'real text' > new.md && gh pr edit 1 -F new.md",
                    "gh issue create -t x -b ''", "gh issue create -t x --body ''"]
        refused += ["cat > new.md <<'E'\n\nE\ngh pr edit 1 --body-file new.md", "echo '' > new.md; gh pr edit 1 --body-file new.md"]
        allowed += ["gh pr edit 1 --body \"$(cat full.md)\"", "gh pr edit 1 --body \"$TEXT\"", "echo gh pr edit 1 --body-file gone.md",
                    "gh pr edit 1 --body \"$(cat <<'EOF'\nreal text\nEOF\n)\"", "gh api x --input - <<'E'\n{}\nE", *kit.disguised("gh pr edit 1 --body-file full.md")]
        bad += [f"not refused: {line}" for line in refused if not empty_body(line, top)]
        bad += [f"refused: {line} ({empty_body(line, top)})" for line in allowed if empty_body(line, top)]
    return kit.report("guard.emptybody", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
