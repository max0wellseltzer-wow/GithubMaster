"""Ask before a session, well under way, edits a file its prompt prefix is made of: the edit breaks the prompt cache.

    PreToolUse hook for Edit, Write, MultiEdit, NotebookEdit and Bash:  python -S -B .claude/hooks/cache_freeze.py
    python cache_freeze.py --selftest

The prompt cache is a strict prefix: the tool list, the system prompt, then the messages. Bytes that change near the
start make every later request of the session a cache write again (Anthropic, "How Claude Code uses prompt
caching"). Some of those bytes come from files in the repo, and a session edits them as it would any file:
`.claude/settings*.json` (hooks, permissions: a deny rule takes a tool out of the list), `.mcp.json` (servers, so
tools), `.claude/skills/**`, `.claude/agents/**` and `.claude/output-styles/**` (their names and descriptions sit in
the prefix), and the files a session reads only at its start: CLAUDE.md and CLAUDE.local.md at the repo's root or in
.claude/, `.claude/rules/**`, and each script a SessionStart hook in the repo's settings runs. cache.lint finds a
start hook whose text changes on its own; this is the other half, the session changing those files by hand.

When the tool is about to write one of those files (Bash: a command with a write in it, `>`, `tee`, `sed -i`, `cp`,
`mv`, `rm`, `truncate`, that names the file; a crude match, said so), and the session has had more than GRACE of
its own prompts (counted in `transcript_path`; a young session has little cache to lose), the hook answers "ask":
editing this file mid-session may make the rest of this session's requests cache writes; cheaper to note the
change and make it at the session's end, or in a new session. Each file is asked about once per session (the
session ids and files asked are kept in .claude/cache-freeze.json, which the hook lists once in the clone's
.git/info/exclude); a second edit of the same file passes. It never
refuses by itself; where nobody can be asked (`-p` runs), Claude Code treats "ask" as a refusal, which is the
intent: an unattended run does not rebuild its own prefix. `CACHE_FREEZE=off` in the environment turns it off.

Which of these files Claude Code reloads in the middle of a session (and so changes this session's prefix) and
which it reads only at the next start (and so changes the next session's first request only) is not measured
here: settings and skills are watched live, by the docs; CLAUDE.md is read at start. Both kinds are asked about,
since the change is cheaper made once at a session's end than spread across several sessions' first requests.
nearest: cache.lint (start hooks that change between starts) and cache.keep (a model switch); delta: an edit by
the session itself. Cost: one Python start per Edit/Write/Bash call, no text unless it asks. Standard library only.
"""
from __future__ import annotations

import functools
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]


def hookkit_module():
    """kits/hookkit.py, loaded only when a call needs it: it is long, and compiling it was most of this hook's time on
    every call that writes no script and no prefix file."""
    import hookkit
    return hookkit


GRACE = 3
STATE = Path(".claude") / "cache-freeze.json"
WRITE = re.compile(r"(?<![<>=&\d])>>?(?!&)|\btee\b|\bsed\b[^|;&]*\s-i|\b(cp|mv|rm|truncate|install)\b")
WRITES_CODE = re.compile(r"""open\([^)]*,\s*(mode=)?["'][wax]|\.write_(text|bytes)\(|writeFile(Sync)?\(""")
SCRIPT = re.compile(r"\.(py|sh|ps1|js|mjs|cjs|ts|rb)$")
LIVE = re.compile(r"^(\.claude/settings(\.local)?\.json|\.mcp\.json|\.claude/(skills|agents|output-styles|rules)/.+"
                  r"|(\.claude/)?CLAUDE(\.local)?\.md)$")


def start_scripts(repo: Path) -> set:
    """The repo-relative paths of the scripts the repo's SessionStart hooks run."""
    found = set()
    # the settings files, switchboard slots and startpack.txt lines: a start hook only a slot or the list names
    # was not frozen (2026-12-18). The line that runs them stays: its script shapes the start too
    for command in [row["command"] for row in hookkit_module().hooks_in_force(repo) if row["event"] == "SessionStart"]:
        # a quoted word is one path when that file is there (the repo's path may hold spaces), else its own
        # words (`bash -c "python a.py"` names a.py); the variable is filled in after the split (2026-12-04)
        fill = lambda text: text.replace("$CLAUDE_PROJECT_DIR", str(repo))   # noqa: E731
        quoted = [w.strip("\"'") for w in re.findall(r"\"[^\"]*\"|'[^']*'|\S+", command)]
        for word in dict.fromkeys(fill(part) for w in quoted for part in ([w] if (repo / fill(w)).is_file() else w.split())):
            if SCRIPT.search(word):
                path = Path(word) if Path(word).is_absolute() else repo / word
                try:
                    found.add(path.resolve().relative_to(repo.resolve()).as_posix())
                except ValueError:
                    pass
    return found


def prefix_file(path: str, repo: Path, starts) -> str | None:
    """`path` relative to the repo when it is a file the prompt prefix is made of, else None."""
    try:
        full = (repo / path).resolve() if not Path(path).is_absolute() else Path(path).resolve()
        rel = full.relative_to(repo.resolve()).as_posix()
    except (ValueError, OSError):
        return None
    return rel if LIVE.match(rel) or SCRIPT.search(rel) and rel in starts() else None


def written(command: str, depth: int = 0) -> list:
    """The words of a shell line that name something it writes: redirect targets and the operands of writers."""
    if os.name == "nt":
        command = command.replace("\\", "/")             # shlex would drop a Windows path's backslashes
    lex = shlex.shlex(command.replace("\\\n", " ").replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split, lex.commenters = True, ""
    try:
        words = list(lex)
    except ValueError:                                     # unreadable: any word may be the target
        return re.split(r"[\s>'\"();|&]+", command) if WRITE.search(command) else []
    found, argv, redirect = [], [], False
    for word in [*words, ";"]:
        if set(word) <= set("();<>|&"):
            redirect = ">" in word
            if not redirect and "<" not in word:
                found += operands(argv, depth)
                argv = []
        elif redirect:
            found.append(word)
            redirect = False
        else:
            argv.append(word)
    return found


def operands(argv: list, depth: int) -> list:
    """What one command (its words, redirects taken out) writes, removes or replaces."""
    while argv and (re.match(r"\w+=|-|\d+$", argv[0]) or argv[0] in
                    ("sudo", "env", "nohup", "time", "timeout", "nice", "command", "then", "do", "else", "if", "{", "!")):
        argv = argv[1:]
    if not argv:
        return []
    name, rest = argv[0].rsplit("/", 1)[-1], argv[1:]
    plain = [word for word in rest if not word.startswith("-")]
    if name in ("tee", "rm", "mv", "truncate", "set-content", "Set-Content", "Out-File", "Remove-Item"):
        return plain
    if name in ("cp", "install", "ln"):
        return plain[-1:]
    if name in ("sed", "perl") and any(re.match(r"-\w*i|--in-place", word) for word in rest):
        return plain
    if name == "git" and plain[:1] and plain[0] in ("checkout", "restore", "rm", "mv"):
        return plain[1:]
    if name in ("find", "xargs") and re.search(r"-delete\b|\b(rm|mv|truncate|tee)\b", " ".join(rest)):
        return rest
    if depth < 3 and name in ("bash", "sh", "zsh") and "-c" in rest[:-1]:
        return written(rest[rest.index("-c") + 1], depth + 1)
    code = " ".join(rest)
    if re.match(r"(python[\d.]*|py|node)$", name) and WRITES_CODE.search(code):
        return re.findall(r"[\"']([^\"'\n]+)[\"']", code)
    return []


def targets(told: dict, repo: Path) -> list:
    tool, given = told.get("tool_name"), told.get("tool_input") or {}
    if not isinstance(given, dict):
        return []
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        words = [str(given.get("file_path") or given.get("notebook_path") or "")]
    elif tool in ("Bash", "PowerShell"):
        words = written(str(given.get("command") or ""))
    else:
        return []
    if not words:
        return []
    starts = functools.lru_cache(maxsize=None)(lambda: start_scripts(repo))   # read once, and only for a script
    return sorted({hit for w in words if w for hit in [prefix_file(w, repo, starts)] if hit})


def prompts(transcript: str) -> int:
    """How many prompts the session's own person (or caller) has sent: user lines that are not tool results."""
    count = 0
    try:
        with open(transcript, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                if '"type":"user"' not in line.replace(" ", "") or '"tool_result"' in line:
                    continue
                try:
                    told = json.loads(line)
                except ValueError:
                    continue
                count += told.get("type") == "user" and not any(told.get(k) for k in ("isMeta", "isCompactSummary", "isSidechain"))
    except OSError:
        return 0
    return count


def reply(told: dict, repo: Path) -> dict | None:
    if os.environ.get("CACHE_FREEZE") == "off" or told.get("hook_event_name", "PreToolUse") != "PreToolUse":
        return None
    hits = targets(told, repo)
    if not hits or prompts(str(told.get("transcript_path") or "")) <= GRACE:
        return None
    state_file, session = repo / STATE, str(told.get("session_id") or "?")
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    asked = set(state.get(session) or [])
    new = [hit for hit in hits if hit not in asked]
    if not new:
        return None
    state = {session: sorted(asked | set(new))} | {k: v for k, v in state.items() if k != session}
    try:
        if not state_file.exists():
            hookkit_module().exclude(repo, STATE.as_posix())
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps(dict(list(state.items())[:20]), indent=1), encoding="utf-8")
    except OSError:
        pass
    reason = (f"cache.freeze: {', '.join(new)} is part of what every request of a session starts with. Editing it "
              f"mid-session may make the rest of this session's requests cache writes instead of cache reads, and "
              f"changes the next session's start. Cheaper: note the change and make it at the session's end, or in a "
              f"new session. Asked once per file per session.")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": reason}}


def selftest() -> int:
    import tempfile
    repo, bad = Path(tempfile.mkdtemp()), []
    (repo / ".claude" / "hooks").mkdir(parents=True)
    (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
        {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/packet.py"'}]}]}}), encoding="utf-8")
    old = repo / "old.jsonl"
    old.write_text("\n".join(json.dumps(x) for x in [{"type": "user", "message": {"content": "go"}}] * 5
                   + [{"type": "user", "isCompactSummary": True, "message": {"content": "This session is being continued"}}]
                   + [{"type": "user", "message": {"content": [{"type": "tool_result"}]}}] * 9), encoding="utf-8")
    young = repo / "young.jsonl"
    young.write_text(json.dumps({"type": "user", "message": {"content": "go"}}), encoding="utf-8")
    bad += [f"prompts counted {prompts(str(old))}, not 5 (tool results and a summary are no prompts)"] * (prompts(str(old)) != 5)

    def ask(tool: str, given: dict, transcript: Path = old, session: str = "s1") -> dict | None:
        return reply({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given,
                      "transcript_path": str(transcript), "session_id": session}, repo)

    for path in ("CLAUDE.md", ".claude/CLAUDE.md", ".claude/settings.json", ".claude/settings.local.json", ".mcp.json",
                 ".claude/skills/x/SKILL.md", ".claude/agents/a.md", ".claude/rules/r.md", ".claude/hooks/packet.py",
                 str(repo / "CLAUDE.local.md")):
        got = ask("Edit", {"file_path": path})
        bad += [f"an edit of {path} was not asked about"] * (not got or got["hookSpecificOutput"]["permissionDecision"] != "ask")
    bad += ["a second edit of the same file was asked about again"] * (ask("Edit", {"file_path": "CLAUDE.md"}) is not None)
    bad += ["another session was not asked"] * (ask("Write", {"file_path": "CLAUDE.md"}, session="s2") is None)
    for path in ("src/app.py", "docs/CLAUDE.md", ".claude/hooks/other.py", "/etc/passwd", ""):
        bad += [f"an edit of {path!r} was asked about"] * (ask("Edit", {"file_path": path}, session="s3") is not None)
    bad += ["a young session was asked"] * (ask("Edit", {"file_path": "CLAUDE.md"}, young, "s4") is not None)
    bad += ["a Bash write to settings was not asked"] * (ask("Bash", {"command": "echo '{}' > .claude/settings.json"}, session="s5") is None)
    bad += ["a sed -i of CLAUDE.md was not asked"] * (ask("Bash", {"command": "sed -i 's/a/b/' CLAUDE.md"}, session="s6") is None)
    bad += ["a Bash read of CLAUDE.md was asked"] * (ask("Bash", {"command": "cat CLAUDE.md | head"}, session="s7") is not None)
    bad += ["2>&1 was taken for a write"] * (ask("Bash", {"command": "grep x CLAUDE.md 2>&1"}, session="s8") is not None)
    py = """python3 -c "open('CLAUDE.md','w').write('x')" """
    for n, command in enumerate(("echo x 1> CLAUDE.md", "echo x 2>CLAUDE.md", "git checkout HEAD~1 -- CLAUDE.md",
                                 "git restore .mcp.json", py, "cd . && rm -f CLAUDE.md", "bash -c 'echo x > CLAUDE.md'",
                                 "cat x | tee -a CLAUDE.md", "cp new.md CLAUDE.md", "find . -name CLAUDE.md -exec rm {} +",
                                 "sudo mv CLAUDE.md old.md", "if true; then truncate -s0 CLAUDE.md; fi")):
        bad += [f"a write was not asked about: {command}"] * (ask("Bash", {"command": command}, session=f"w{n}") is None)
    for n, command in enumerate(("cat CLAUDE.md > /tmp/x", "npm install && cat CLAUDE.md", "cp CLAUDE.md /tmp/x",
                                 "echo 'run rm CLAUDE.md' ", "grep x CLAUDE.md > out.txt; rm out.txt",
                                 "git diff CLAUDE.md > d.patch", """python3 -c "print(open('CLAUDE.md').read())" """)):
        bad += [f"a read was asked about: {command}"] * (ask("Bash", {"command": command}, session=f"r{n}") is not None)
    bad += ["a Read was asked about"] * (ask("Read", {"file_path": "CLAUDE.md"}, session="s9") is not None)
    os.environ["CACHE_FREEZE"] = "off"
    bad += ["CACHE_FREEZE=off was not heeded"] * (ask("Edit", {"file_path": ".mcp.json"}, session="s10") is not None)
    del os.environ["CACHE_FREEZE"]
    bad += ["garbage was answered"] * (reply({"tool_name": "Edit", "tool_input": "x"}, repo) is not None)
    clone = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(clone)], capture_output=True)
    (clone / "CLAUDE.md").write_text("x", encoding="utf-8")
    for _ in range(2):
        reply({"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {"file_path": "CLAUDE.md"},
               "transcript_path": str(old), "session_id": f"g{_}"}, clone)
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=clone, capture_output=True,
                            text=True).stdout
    bad += [f"the state file is not kept out of git: {status!r}"] * ("cache-freeze" in status or not (clone / STATE).is_file())
    bad += ["the state file is listed in .gitignore"] * (clone / ".gitignore").exists()
    excluded = (clone / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    bad += ["the exclude line is there more than once"] * (excluded.count(STATE.as_posix()) != 1)
    for item in bad:
        print("  " + item)
    print("CACHE FREEZE FAILED" if bad else "CACHE FREEZE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        told = json.loads(sys.stdin.read() or "{}")
        answer = reply(told, Path(os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or "."))
        if answer:
            print(json.dumps(answer))
    except Exception:
        pass
    sys.exit(0)
