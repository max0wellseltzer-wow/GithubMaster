"""The few lines every small hook needs, kept once: read the event, find the checkout and its git folder, answer.
Standard library only. A piece that uses it copies it beside its own script (`place(KITS, repo, "hookkit.py")`),
so an installed hook imports it as a neighbour, the way `python -S` allows.

    ev = event()                     the hook's JSON from stdin ({} when there is none or it is not JSON)
    run(reply)                       main for a hook: reply(ev) -> dict | None, printed as JSON; never raises.
                                     An error it swallows is logged to hookkit-errors.jsonl in the git folder
    root(ev) / home(top)             the checkout a hook judges (from the event's cwd) / its git folder, for state
    git(top, *args)                  git's stdout, "" on any failure
    load(top, name) / save(...)      a small JSON state file in the git folder: never tracked, one per worktree
    exclude(top, rel)                a state file kept in the checkout: listed once in the clone's .git/info/exclude
    context(event_name, text)        text added to what the session reads (SessionStart, UserPromptSubmit, ...)
    deny(text)                       a PreToolUse refusal, with the reason the session is shown
    block(text)                      Stop / PostToolUse: send the session back with the reason
    replace(response, text)          PostToolUse: the session reads text in place of a shell command's stdout
    prompt(ev) / command(ev)         the prompt of a UserPromptSubmit / the command of a Bash call
    transcript(ev) / tool_uses(rows) the session's transcript rows ([] when its file is missing) / its tool calls
    writes(name, ask) / lines(...)   the files one tool call writes (Edit, Write, MultiEdit, NotebookEdit, and shell
                                     commands: redirects, tee, cp/mv, sed -i, touch...) / the lines it writes
    sandbox()                        a throwaway git repo for a selftest, with one commit
    report(name, bad)                prints each problem and "<NAME> OK" or "<NAME> FAILED"; the exit code

    python hookkit.py --selftest
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KITS = Path(__file__).resolve().parent     # where an installer finds this file to copy it


def event() -> dict:
    try:
        got = json.loads(sys.stdin.read() or "{}")
    except (ValueError, OSError):
        return {}
    return got if isinstance(got, dict) else {}


def run(reply) -> None:
    """A hook's main: whatever goes wrong, the session goes on as if the hook were not there."""
    ev = {}
    try:
        ev = event()
        answer = reply(ev)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception as err:
        swallowed(ev, err)
    sys.exit(0)


ERRORS, KEEP = "hookkit-errors.jsonl", 50


def swallowed(ev: dict, err: BaseException) -> None:
    """The error run() swallowed, one JSON line in the git folder (the newest KEEP kept), so a hook that fails in
    silence can still be found: watch.swallowed reads it. Never raises."""
    try:
        import time
        import traceback
        where = traceback.extract_tb(err.__traceback__)[-1:] or [None]
        line = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "hook": Path(sys.argv[0]).name,
                "event": str(ev.get("hook_event_name") or ""), "error": f"{type(err).__name__}: {err}"[:300],
                "line": f"{Path(where[0].filename).name}:{where[0].lineno}" if where[0] else ""}
        path = home(root(ev)) / ERRORS
        old = path.read_text(encoding="utf-8").splitlines()[-(KEEP - 1):] if path.is_file() else []
        path.write_text("\n".join(old + [json.dumps(line)]) + "\n", encoding="utf-8")
    except Exception:
        pass


def git(top, *args: str, given: dict | None = None) -> str:
    """git run in `top`. Every GIT_* variable is dropped: git exports its index, folder, author and date to its own
    hooks, so from pre-commit a selftest's sandbox would reach the real repo. The folder alone decides. `given`
    adds variables on purpose (a selftest's dated commit: {"GIT_AUTHOR_DATE": ...})."""
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, **(given or {})}
    try:
        return subprocess.run(["git", *args], cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=60, env=env).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def gh(args: list) -> str:
    """The GitHub CLI's stdout, "" without gh or on any failure (15 s at most). A selftest replaces the module's
    own `gh` name, not this function."""
    exe = shutil.which("gh")
    if not exe:
        return ""
    try:
        done = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout if done.returncode == 0 else ""


def root(ev: dict) -> Path:
    """The checkout the session works in: a worktree's own folder, not the main checkout's."""
    start = Path(ev.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    top = git(start, "rev-parse", "--show-toplevel").strip()
    return Path(top) if top else start


def home(top) -> Path:
    """The checkout's git folder (a worktree has its own), or .claude/ where there is no git."""
    found = git(top, "rev-parse", "--absolute-git-dir").strip()
    return Path(found) if found else Path(top) / ".claude"


def exclude(top, rel: str) -> None:
    """List rel (a path in the checkout, a folder ending in /) once in the clone's own .git/info/exclude, unless
    git already ignores it. For state a hook keeps in the checkout: no .gitignore line (a change to commit) and no
    installer needed, so it works run from a plugin, where no installer runs. Nothing where there is no git."""
    if git(top, "check-ignore", rel).strip():
        return
    where = git(top, "rev-parse", "--git-path", "info/exclude").strip()
    if not where:
        return
    path = Path(where) if Path(where).is_absolute() else Path(top) / where
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        old = path.read_text(encoding="utf-8") if path.is_file() else ""
        path.write_text(old + ("\n" if old and not old.endswith("\n") else "") + rel + "\n", encoding="utf-8")
    except OSError:
        pass


def load(top, name: str, default=None):
    try:
        return json.loads((home(top) / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {} if default is None else default


def save(top, name: str, value) -> None:
    path = home(top) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=1), encoding="utf-8")


def context(name: str, text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": text}}


def deny(text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": text}}


def block(text: str) -> dict:
    return {"decision": "block", "reason": text}


def replace(response: dict, text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                   "updatedToolOutput": {**response, "stdout": text}}}


# Text the harness delivers as a prompt that no person typed: a background task's notice, a GitHub wake, a helper
# agent's report, a system reminder. Until 2026-12-03 every prompt hook read them as the owner's words: memory filed
# commit messages as "said earlier by the owner", and a task notice was answered as "instructions asked".
MACHINE_TAGS = ("task-notification", "wake", "agent-message", "system-reminder", "webhook-payload")
MACHINE_HEADS = ("[SYSTEM NOTIFICATION", "[Subagent hand-back]")
SPACE = " \t\r\n\f\v"          # the native port's set: str.lstrip() alone would also take U+00A0 and others


def _block(text: str, tag: str) -> tuple[int, int]:
    """(start, end) of the first <tag ...>...</tag> block, the tag name followed by '>' or a space so a person's
    '<wakeup' or '<wake?' is not one; (-1, -1) when there is none."""
    at = 0
    while True:
        start = text.find("<" + tag, at)
        if start < 0:
            return -1, -1
        after = text[start + len(tag) + 1:start + len(tag) + 2]
        if after == ">" or (after != "" and after in SPACE):
            end = text.find("</" + tag + ">", start + 1)
            return (start, end + len(tag) + 3) if end >= 0 else (-1, -1)
        at = start + 1


def from_person(text: str) -> str:
    """The part of a prompt a person wrote: nothing when the prompt is machine-delivered, else the prompt without
    its machine-delivered blocks. Plain string search, so the native port (hookkit.hpp) is the same few lines."""
    if text.lstrip(SPACE).startswith(MACHINE_HEADS):
        return ""
    for tag in MACHINE_TAGS:
        while True:
            start, end = _block(text, tag)
            if start < 0:
                break
            text = text[:start] + text[end:]
    return text


def prompt(ev: dict) -> str:
    return from_person(str(ev.get("prompt") or ""))


def command(ev: dict) -> str:
    ask = ev.get("tool_input") or {}
    return str(ask.get("command") or "") if isinstance(ask, dict) else ""


# --- What a session did, read from its transcript -------------------------------------------------------------
# Sessions write files with the shell as well as with the editing tools (a live run, 2026-11-30, wrote all its code
# with `cat >> file <<EOF`), so a hook that counts only Edit/Write misses real edits. The shell part is the layout
# guard's parser (loadout/guards/layout/guard.py, shell_targets) cut down to "which files does this command write".

EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
SHELL_TOOLS = ("Bash", "PowerShell")
_HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?")
_SPLIT = re.compile(r"\|\||&&|[;|\n]")


def _segments(body: str) -> list:
    """The simple commands of a shell line: split on ||, &&, ;, | and newlines OUTSIDE quotes only. A plain regex
    split also cut inside quotes, so `grep "a\\|>b" f` gave a piece `>b" f` read as a write to `b"` (found
    2026-12-05: breath.ladder refused a grep for conflict markers)."""
    out, cur, quote, i = [], [], "", 0
    while i < len(body):
        ch = body[i]
        if quote:
            cur.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < len(body):
                cur.append(body[i + 1])
                i += 1
            elif ch == quote:
                quote = ""
        elif ch == "\\" and i + 1 < len(body):
            cur += [ch, body[i + 1]]
            i += 1
        elif ch in "'\"":
            quote = ch
            cur.append(ch)
        elif ch in ";|\n" or body.startswith("&&", i):
            out.append("".join(cur))
            cur = []
            i += 1 if body.startswith(("&&", "||"), i) else 0
        else:
            cur.append(ch)
        i += 1
    return out + ["".join(cur)]
_NOWHERE = {"/dev/null", "NUL", "nul", "/dev/stdout", "/dev/stderr"}
_TAKES_LAST = {"cp", "mv", "install", "ln", "rsync"}
_ALL_PLAIN = {"touch", "tee"}
_PY_WRITE = re.compile(r"\.write_(?:text|bytes)\(|\bopen\([^)]*,\s*['\"][wax]")


def transcript(ev: dict) -> list:
    """The transcript's rows (dicts). [] when the event names no file or the file is not there: with
    --no-session-persistence Claude Code hands hooks a transcript_path where no file exists (probe, 2026-11-30)."""
    try:
        text = Path(str(ev.get("transcript_path") or "")).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    rows = []
    for line in text.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        rows += [row] if isinstance(row, dict) else []
    return rows


def tool_uses(rows: list):
    """(row number, tool name, input) for each tool call the assistant made, in order."""
    for n, row in enumerate(rows):
        msg = row.get("message") or {}
        parts = msg.get("content") if isinstance(msg, dict) and msg.get("role") == "assistant" else None
        for part in parts if isinstance(parts, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                ask = part.get("input")
                yield n, str(part.get("name") or ""), ask if isinstance(ask, dict) else {}


def heredocs(command: str) -> tuple:
    """(the command with every heredoc body taken out, the bodies)."""
    text, bodies, position = command, [], 0
    while True:
        found = _HEREDOC.search(text, position)
        if not found:
            return text, bodies
        head, rest = text[:found.start()], text[found.end():].split("\n")
        first, rest = rest[0], rest[1:]
        for index, line in enumerate(rest):
            if line.strip() == found.group(1):
                bodies.append("\n".join(rest[:index]))
                rest = rest[index + 1:]
                break
        else:
            bodies.append("\n".join(rest))
            rest = []
        text = head + first + "\n" + "\n".join(rest)
        position = len(head) + len(first)


def shell_writes(command: str) -> list:
    """The files a shell command writes, as written in it (not resolved). "(python)" for a Python one-liner that
    writes a file it does not name in a way that can be read here."""
    body, _ = heredocs(command or "")
    found = []
    for segment in _segments(body.replace(">|", ">")):
        try:
            words = shlex.split(segment.strip(), posix=True)
        except ValueError:
            words = segment.split()
        if not words:
            continue
        for i, word in enumerate(words):        # redirects: > f, >> f, >f, 1>f; not 2>&1, not /dev/null
            m = re.fullmatch(r"(?:\d?)(>>?)(.*)", word)
            if not m or m.group(2).startswith("&"):
                continue
            target = m.group(2) or (words[i + 1] if i + 1 < len(words) else "")
            if target and target not in _NOWHERE and not target.startswith("&"):
                found.append(target)
        name = words[0].replace("\\", "/").rsplit("/", 1)[-1]
        plain = [w for w in words[1:] if not w.startswith("-") and not re.match(r"\d?>", w)]
        if name in _TAKES_LAST and len(plain) >= 2:
            found.append(plain[-1])
        elif name in _ALL_PLAIN:
            found.extend(w for w in plain if w not in _NOWHERE)
        elif name == "sed" and any(w == "-i" or w.startswith("-i") or w == "--in-place" for w in words[1:]):
            found.extend(plain[1:])
        elif name == "perl" and any(w.startswith("-") and "i" in w for w in words[1:]):
            found.extend(plain[1:])
        elif re.fullmatch(r"python[\d.]*", name) and _PY_WRITE.search(segment):
            found.append("(python)")
    return found


def writes(name: str, ask: dict) -> list:
    """The files one tool call writes: [] when it writes none."""
    if name in EDIT_TOOLS:
        path = ask.get("file_path") or ask.get("notebook_path")
        return [str(path)] if path else ["(unnamed)"]
    if name in SHELL_TOOLS:
        return shell_writes(str(ask.get("command") or ""))
    return []


def block_writes(block: dict) -> list:
    """writes() of one tool_use block of a transcript row."""
    ask = block.get("input")
    return writes(str(block.get("name") or ""), ask if isinstance(ask, dict) else {})


def lines(name: str, ask: dict) -> int:
    """How many lines one tool call writes (0 when it writes none). A shell write counts its heredoc bodies' lines,
    or 1 when it has none (a sed -i, a redirect of a command's output)."""
    if name == "Edit":
        return str(ask.get("new_string") or "").count("\n") + 1
    if name == "Write":
        return str(ask.get("content") or "").count("\n") + 1
    if name == "MultiEdit":
        return sum(str(e.get("new_string") or "").count("\n") + 1 for e in ask.get("edits") or [] if isinstance(e, dict))
    if name == "NotebookEdit":
        return str(ask.get("new_source") or "").count("\n") + 1
    if name in SHELL_TOOLS and writes(name, ask):
        _, bodies = heredocs(str(ask.get("command") or ""))
        return sum(b.count("\n") + 1 for b in bodies) or 1
    return 0


def sandbox() -> Path:
    top = Path(tempfile.mkdtemp(prefix="hookkit-"))
    for args in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
                 ("config", "commit.gpgsign", "false")):
        git(top, *args)
    (top / "README.md").write_text("# t\n", encoding="utf-8")
    git(top, "add", "README.md")
    git(top, "commit", "-q", "--no-verify", "-m", "first")
    return top


def report(name: str, bad: list) -> int:
    for item in bad:
        print("  " + item)
    print(f"{name} FAILED" if bad else f"{name} OK")
    return 1 if bad else 0


def selftest() -> int:
    top = sandbox()
    bad = ["sandbox has no commit"] * (not git(top, "log", "--oneline").strip())
    bad += ["root did not find the checkout"] * (root({"cwd": str(top)}).resolve() != top.resolve())
    bad += ["home is not the git folder"] * (home(top).name != ".git")
    save(top, "hookkit-test.json", {"a": 1})
    bad += ["state did not round-trip"] * (load(top, "hookkit-test.json") != {"a": 1})
    bad += ["missing state is not {}"] * (load(top, "none.json") != {})
    bad += ["deny lost its reason"] * (deny("x")["hookSpecificOutput"]["permissionDecisionReason"] != "x")
    bad += ["replace lost stderr"] * (replace({"stderr": "e"}, "n")["hookSpecificOutput"]["updatedToolOutput"]
                                      != {"stderr": "e", "stdout": "n"})
    os.environ["GIT_INDEX_FILE"] = str(top / "elsewhere")
    bad += ["a hook's GIT_INDEX_FILE reached the sandbox"] * ("README.md" not in git(top, "ls-files"))
    del os.environ["GIT_INDEX_FILE"]
    bad += ["command not read"] * (command({"tool_input": {"command": "ls"}}) != "ls")
    gt = chr(62)                                     # ">" spelled out: a guard reading this file sees no redirect
    for line, want in {'grep -c "<<<<<<<\\|' + gt * 7 + '" f': [], 'grep -E "^(a|' + gt + '{7})" f': [],
                       "echo 'a;b' " + gt + " e": ["e"], "a && echo x " + gt * 2 + " c; echo y " + gt + " d": ["c", "d"],
                       "cat a | tee b": ["b"]}.items():
        bad += [f"shell_writes({line!r}) gave {shell_writes(line)}, not {want}"] * (shell_writes(line) != want)
    swallowed({"cwd": str(top), "hook_event_name": "Stop"}, ValueError("boom"))
    logged = (home(top) / ERRORS).read_text(encoding="utf-8") if (home(top) / ERRORS).is_file() else ""
    bad += ["a swallowed error was not logged"] * ("ValueError: boom" not in logged or '"Stop"' not in logged)
    cases = {"cat > a.py <<'EOF'\nx = 1\ny = 2\nEOF": (["a.py"], 2),
             "cat >> 'my file.txt' <<EOF\nhello > world.txt\nEOF": (["my file.txt"], 1),
             "pytest -q 2>&1 | tail -5": ([], 0), "ls > /dev/null": ([], 0), "echo hi >out.txt": (["out.txt"], 1),
             "sed -i 's/a/b/' x.py y.py": (["x.py", "y.py"], 1), "cp a.py b.py && mv c d": (["b.py", "d"], 1),
             "git commit -m \"$(cat <<'EOF'\nmsg > not a file\nEOF\n)\"": ([], 0),
             "printf 'x' | tee log.txt": (["log.txt"], 1), "grep -n foo bar.py": ([], 0),
             "python3 -c \"open('z.txt', 'w').write('1')\"": (["(python)"], 1)}
    for shell, (want, count) in cases.items():
        got = writes("Bash", {"command": shell})
        bad += [f"writes({shell!r}) = {got}, not {want}"] * (got != want)
        bad += [f"lines({shell!r}) = {lines('Bash', {'command': shell})}, not {count}"] * (
            lines("Bash", {"command": shell}) != count)
    bad += ["an Edit's file not read"] * (writes("Edit", {"file_path": "a.py"}) != ["a.py"])
    bad += ["a missing transcript is not []"] * (transcript({"transcript_path": str(top / "none.jsonl")}) != [])
    (top / "t.jsonl").write_text(json.dumps({"message": {"role": "assistant", "content": [
        {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}}) + "\nnot json\n", encoding="utf-8")
    got = list(tool_uses(transcript({"transcript_path": str(top / "t.jsonl")})))
    bad += [f"tool_uses read {got}"] * (got != [(0, "Bash", {"command": "ls"})])
    return report("HOOKKIT", bad)


if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]:
    sys.exit(selftest())
