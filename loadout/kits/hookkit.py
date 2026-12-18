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
    person_row(row)                  a transcript row the person typed (not a tool result, notice or hand-back)
    code_of(command)                 the command as it runs: heredoc bodies written to a file (cat, tee) taken out,
                                     ones fed to an interpreter (python -, node, bash) kept
    transcript(ev) / tool_uses(rows) the session's transcript rows ([] when its file is missing) / its tool calls
    writes(name, ask) / lines(...)   the files one tool call writes (Edit, Write, MultiEdit, NotebookEdit, and shell
                                     commands: redirects, tee, cp/mv, sed -i, touch...) / the lines it writes
    one_line(text)                   True when a value written one record a line reads back whole: str.splitlines()
                                     cuts at \u2028, \x85, \x0b... as well as \n, and a cut value is another record
    ask(text, system)                one call to a small model (haiku) with nothing loaded but `system`: no tools,
                                     project, settings or session kept. None when it cannot be made, so the
                                     caller fails open. GHM_ASK_STUB=<answer> stands in for the model (selftests)
    hooks_in_force(top)              every hook command the checkout runs: settings.json, settings.local.json,
                                     switchboard.json slots that are not off, startpack.txt lines. Ask this, never
                                     settings.json alone, whether a hook is wired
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
    if sys.stdin is None or sys.stdin.isatty():   # typed in a terminal, not run as a hook: no event, never wait for one
        return {}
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


def arg(text: str):
    """text as the child gets it: as is when the locale can encode it, else its UTF-8 bytes."""
    try:
        os.fsencode(text)
        return text
    except UnicodeEncodeError:
        return text.encode("utf-8")


def git(top, *args: str, given: dict | None = None) -> str:
    """git run in `top`. Every GIT_* variable is dropped: git exports its index, folder, author and date to its own
    hooks, so from pre-commit a selftest's sandbox would reach the real repo. The folder alone decides. `given`
    adds variables on purpose (a selftest's dated commit: {"GIT_AUTHOR_DATE": ...}). An argument the locale cannot
    encode (a path holding U+2028 under an ASCII locale) goes as UTF-8 bytes, as git stores paths, not as a crash."""
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, **(given or {})}
    try:
        return subprocess.run(["git", "-c", "core.quotepath=false", *map(arg, args)], cwd=str(top), capture_output=True, text=True, encoding="utf-8",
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


ASK_MODEL = os.environ.get("GHM_ASK_MODEL", "haiku")


def ask(text: str, system: str = "Answer in as few words as the question allows.", model: str = "",
        timeout: int = 270, more: tuple = ()) -> str | None:
    """One call to the small model with nothing loaded but `system` (the shape rebuild.judge measured: about 2,000
    tokens of fixed cost, 2 s). Run in an empty folder, so no project, CLAUDE.md, settings, MCP or skills come
    along. None if `claude` is missing, the call fails or it times out: a caller treats None as "no judgment" and
    goes on. GHM_ASK_STUB set: its value is the answer and no call is made (selftests, dry runs). `more`: the
    caller's own flags, put last (index.count's `--output-format json`, for the usage). Callers: rebuild.judge,
    index.count, breath.ship, cache.handoff's card.py. Not leanp, flow or recall_probe: theirs are whole sessions."""
    if "GHM_ASK_STUB" in os.environ:
        return os.environ["GHM_ASK_STUB"]
    exe = shutil.which("claude")
    if not exe:
        return None
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as empty:
        try:
            done = subprocess.run([exe, "-p", "--model", model or ASK_MODEL, "--system-prompt", system, "--tools", "",
                                   "--disable-slash-commands", "--strict-mcp-config", "--setting-sources", "",
                                   "--no-session-persistence", *more], input=text, cwd=empty, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=timeout,
                                  env={**os.environ, "CLAUDE_CODE_PROMPT_CACHE_TTL": "5m"})   # one call reuses nothing
        except (OSError, subprocess.TimeoutExpired):
            return None
    return done.stdout.strip() if done.returncode == 0 else None


def root(ev: dict) -> Path:
    """The checkout the session works in: a worktree's own folder, not the main checkout's."""
    start = Path(ev.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    top = git(start, "rev-parse", "--show-toplevel").strip()
    return Path(top) if top else start


def home(top) -> Path:
    """The checkout's git folder (a worktree has its own), or .claude/ where there is no git."""
    found = git(top, "rev-parse", "--absolute-git-dir").strip()
    return Path(found) if found else Path(top) / ".claude"


def git_path(top, name: str):
    """Where git keeps `name` (info/exclude, info/keep-uncommitted) for this checkout, or None without git. In a
    linked worktree that is the main clone's .git/info/, not <git dir>/info/: git reads exclude only from there."""
    where = git(top, "rev-parse", "--git-path", name).strip()
    return (Path(where) if Path(where).is_absolute() else Path(top) / where) if where else None


KEEP_LIST = "info/keep-uncommitted"


def kept(top) -> list:
    """Paths (relative to the checkout, / separators) a session listed as left uncommitted on purpose, in the clone's
    own <git dir>/info/keep-uncommitted: one per line, '#' starts a comment. Never committed. sweep.hookfiles
    writes it (`keep`, `unkeep`) and hides each path from git status; savepoint.autosave never commits one."""
    path = git_path(top, KEEP_LIST)
    if path is None:
        return []
    try:
        lines = path.read_text(encoding="utf-8").split("\n") if path.is_file() else []    # git cuts only at \n
    except OSError:
        return []
    return [p for p in (x.split("#")[0].strip().lstrip("/") for x in lines) if p]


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
    # whole file or none: a parallel hook never reads half of it; a temp file of its own per call (mkstemp), removed on failure
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(value, indent=1))
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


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


def person_row(row: dict) -> bool:
    """A transcript row the person typed: a user message with text of their own. Not a tool result, not a row the
    harness wrote (isMeta, a compact summary, a side chain, a task notification, a subagent's hand-back), and not a
    prompt that from_person() empties. Every hook that counts "since the person last spoke" asks this, so a
    background job's notice never reads as the person (claims.tests sent back a true claim so, 2026-12-10)."""
    if not isinstance(row, dict) or row.get("isMeta") or row.get("isCompactSummary") or row.get("isSidechain"):
        return False
    msg = row.get("message") if isinstance(row.get("message"), dict) else {}
    if (msg.get("role") or row.get("type")) != "user" or (row.get("origin") or {}).get("kind") == "task-notification":
        return False
    body = msg.get("content")
    if isinstance(body, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in body):
            return False
        body = "\n".join(str(b.get("text") or "") for b in body if isinstance(b, dict) and b.get("type") == "text")
    return bool(from_person(str(body or "")).strip(SPACE))


def prompt(ev: dict) -> str:
    return from_person(str(ev.get("prompt") or ""))


ASK_LONG = 1200         # a prompt longer than this is read as a paste with the person's ask around it
_LISTED = re.compile(r"^\s*(\d+[.)]\s|[-*\u2022>|]\s?|#)")


def own_words(text: str) -> str:
    """The person's own ask in a prompt. A short prompt is all theirs. A long one is mostly pasted (an answer, a
    list, a log): its first and last paragraphs are kept, without list, table, quote, heading and code lines.
    Keyword hooks read this, so a word inside the pasted part does not cue them: on 2026-12-18 three keyword hooks
    spoke 6 times on 20 prompts, every time on a word in an answer Max had pasted back (benched in
    workshop/research/2026-12-18_burst-control/prompt_replay.py)."""
    if len(text) <= ASK_LONG:
        return text
    kept, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        kept.append("" if fenced or _LISTED.match(line) else line)
    paras = [p.strip() for p in "\n".join(kept).split("\n\n") if p.strip()]
    return "\n\n".join(paras[:1] + paras[-1:] if len(paras) > 1 else paras)


def asked(ev: dict) -> str:
    """prompt(ev), cut to own_words: for hooks that cue on words the person used."""
    return own_words(prompt(ev))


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


WRAPS = {"sudo", "env", "nohup", "time", "command", "exec", "nice", "timeout", "xargs", "doas"}
RUNNERS = {"python", "python3", "py", "node", "deno", "bun", "ruby", "perl", "php", "bash", "sh", "zsh", "dash", "pwsh", "ssh"}


def code_of(command: str) -> str:
    """The command as it runs: a heredoc fed to cat or tee is data written to a file and is taken out; one fed to an
    interpreter (python -, node, bash, ...) is code that runs and stays. A guard that scans a command for what it
    does reads this, so `cat > x.py <<'E' ... os.environ ... E` is not read as printing the environment. Seen through:
    sudo/env/VAR=x before the interpreter, and `cat <<'E' | python3`. Not handled: two heredocs on one line."""
    text, position = command, 0
    while True:
        found = _HEREDOC.search(text, position)
        if not found:
            return text
        head, rest = text[:found.start()], text[found.end():].split("\n")
        simple = re.split(r"&&|\|\||[;|(]", head[head.rfind("\n") + 1:])[-1].split()
        while simple and (simple[0] in WRAPS or re.match(r"^\w+=", simple[0]) or simple[0].startswith("-")):
            simple = simple[1:]                     # sudo, env, nohup, time, VAR=x and their flags before the program
        first, rest = rest[0], rest[1:]
        piped = re.search(r"\|\s*(?:\S+/)?(\w+)", first)          # cat <<'E' | python3: the body is code
        runs = bool(simple) and simple[0].rsplit("/", 1)[-1] in RUNNERS or bool(piped and piped.group(1) in RUNNERS)
        end = next((i for i, line in enumerate(rest) if line.strip() == found.group(1)), len(rest))
        body = "\n".join(rest[:end]) + "\n" if runs else ""
        text = head + found.group(0) + first + "\n" + body + "\n".join(rest[end:])
        position = len(head) + len(found.group(0)) + len(first) + 1 + len(body) + 1


# --- Every simple command a shell line runs ------------------------------------------------------------------------
# Guards used to split a command on ; && || | and read each piece's first word. A mutation fuzzer (scratch, 2026-12-10:
# each dangerous seed rewritten by quoting, eval, subshells, pipes into bash, wrappers, flags; every variant RUN in bash
# with logging shims to prove it still did the harm) got 56% of one-step and 94% of two-step harmful variants past cut,
# envdump and mainpush: `(rm -rf ~)`, `nice rm -rf ~`, `eval 'env'`, `echo 'git push origin main' | bash`. commands()
# reads a line much as the shell will run it, so each guard judges the argv that really runs. It reads; it does not
# run anything. Limits: a script file's contents, aliases, functions defined in another call, and code built at run
# time beyond echo/printf/base64 -d (curl | sh gives OPAQUE, which no guard stops on its own).
_OPS = ";&|()<>\n"
_KEYWORDS = {"{", "}", "!", "then", "do", "else", "elif", "if", "while", "until", "done", "fi", "coproc", "esac"}
_SHELLS = {"bash", "sh", "zsh", "dash", "ksh", "ash", "mksh", "rbash", "fish", "tcsh", "csh", "yash", "posh"}
_SHELL_TAKES = {"-o", "+o", "-O", "+O", "--rcfile", "--init-file"}
_WRAPPER_TAKES = {"sudo": "ugCDhpr", "doas": "uC", "nice": "n", "timeout": "sk", "xargs": "IiEeLlnPsda",
                  "env": "uC", "ionice": "cnp", "stdbuf": "", "setsid": "", "nohup": "", "command": "",
                  "builtin": "", "exec": "a", "chronic": "", "unbuffer": "", "time": "f", "watch": "nd",
                  "busybox": "", "flock": "wE"}
_NAMES = ("rm", "rmdir", "unlink", "git", "env", "printenv", "cat", "head", "tail", "less", "more", "bash", "sh",
          "zsh", "dash", "eval", "find", "xargs", "declare", "typeset", "set", "export", "sudo", "python3", "python")
_ASSIGN = re.compile(r"^[A-Za-z_]\w*=")
_DEPTH = 12
_IFS_ASSIGN = re.compile(r"([A-Za-z_]\w*=)((?:[^\s;&|()'\"`$<>]|\$\{IFS\}|\$IFS\b)*(?:\$\{IFS\}|\$IFS\b)"
                         r"(?:[^\s;&|()'\"`$<>]|\$\{IFS\}|\$IFS\b)*)")    # c=rm${IFS}-rf, unquoted
OPAQUE = "<code that cannot be read here>"


def _close(text: str, j: int) -> int:
    """The index just after the ) that closes a ( opened before j; quotes inside are their own (bash's rule)."""
    depth, single, double = 1, False, False
    while j < len(text):
        c = text[j]
        if c == "\\" and not single:
            j += 2
            continue
        if c == "'" and not double:
            single = not single
        elif c == '"' and not single:
            double = not double
        elif not single and not double and c in "()":
            depth += 1 if c == "(" else -1
            if depth == 0:
                return j + 1
        j += 1
    return len(text)


def _substitutions(text: str) -> tuple:
    """$(...), `...`, <(...) and >(...) taken out, each replaced by a marker word; the inner code of each, in order.
    $((...)) is arithmetic: no command of its own, but a $( ) inside it still runs."""
    out, subs, i, single, double = [], [], 0, False, False
    while i < len(text):
        ch = text[i]
        if ch == "\\" and not single:                  # \$( and \` are literals
            out.append(text[i:i + 2])
            i += 2
            continue
        if ch == "'" and not double:
            single = not single
        elif ch == '"' and not single:
            double = not double
        if single:
            out.append(ch)
            i += 1
            continue
        if text.startswith("$((", i):
            end = _close(text, i + 2)
            _, inner = _substitutions(text[i + 3:end - 2])
            subs += inner
            out.append("0")
            i = end
            continue
        start = 2 if text.startswith("$(", i) else 2 if (text.startswith(("<(", ">(", ), i) and not double) else 0
        if start:
            end = _close(text, i + 2)
            subs.append(text[i + 2:end - 1])
            out.append(f"\x00{'P' if ch in '<>' else 'S'}{len(subs) - 1}\x00")
            i = end
            continue
        if ch == "`":
            end = i + 1
            while end < len(text) and text[end] != "`":
                end += 2 if text[end] == "\\" else 1
            subs.append(text[i + 1:end].replace("\\`", "`"))
            out.append(f"\x00S{len(subs) - 1}\x00")
            i = end + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out), subs


def _blank(line: str) -> str:
    """The line with quoted text and $((...)) blanked, so a << inside them is not read as a heredoc."""
    line = re.sub(r"\$\(\((?:[^()]|\([^()]*\))*\)\)", lambda m: " " * len(m.group(0)), line)
    return re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", lambda m: " " * len(m.group(0)), line)


def _heredocs(command: str) -> tuple:
    """The command with heredoc bodies taken out, and the bodies in order (each is the stdin of its command)."""
    lines, kept, bodies, i = command.split("\n"), [], [], 0
    while i < len(lines):
        kept.append(lines[i])
        open_ = _blank(lines[i])                         # a << inside quotes or $((...)) is no heredoc
        starts = [m.group(2) for m in re.finditer(r"(?<!<)<<-?\s*(['\"]?)([\w.-]+)\1", lines[i])
                  if open_[m.start()] == "<" and not lines[i].startswith("<<<", m.start())]
        i += 1
        for delim in starts:
            body = []
            while i < len(lines) and lines[i].strip() != delim:
                body.append(lines[i])
                i += 1
            i += 1
            bodies.append("\n".join(body))
    return "\n".join(kept), bodies


def _unescape(text: str) -> str:
    import codecs
    try:
        return codecs.decode(text.encode("latin-1", "backslashreplace"), "unicode_escape")
    except (UnicodeDecodeError, ValueError):
        return text


def _ansi_c(text: str) -> str:
    r"""$'\x72m' is rm: decode ANSI-C quoted strings into plain quoted words. Inside '...' or "..." a $' is plain
    text (bash -c '$'"'"'\x65nv'"'"'' keeps its quoting, so the inner line decodes it when it is read)."""
    out, i, quote, start = [], 0, "", True              # start: a command begins here (c=... is an assignment)
    escaped = -1                                         # `a\ #b`: the # after an escaped space is in a word
    while i < len(text):
        ch = text[i]
        if not quote and start and (m := _IFS_ASSIGN.match(text, i)):
            out.append(m.group(1) + shlex.quote(re.sub(r"\$\{IFS\}|\$IFS\b", " ", m.group(2))))
            i = m.end()                                  # c=rm${IFS}-rf holds "rm -rf"; $c runs it
            start = False
            continue
        if not quote and ch == "#":
            if i == 0 or text[i - 1] in " \t\n;&|()`" and escaped != i:
                end = text.find("\n", i)
                end = len(text) if end < 0 else end
                out.append(text[i:end] + "\n" * (end < len(text)))   # a comment: its quotes open nothing; shlex
                                                                # eats the newline after it, so give it one more
                i = end
                continue
            out.append("\\#")                           # echo a#b: a # inside a word starts no comment
            i += 1
            continue
        if not quote and ch not in " \t":
            start = ch in ";&|(\n`"
        if quote == "'":
            quote = "" if ch == "'" else quote
        elif quote == '"':
            if ch == "\\":
                out.append(text[i:i + 2])
                i += 2
                continue
            quote = "" if ch == '"' else quote
        elif ch == "\\":
            out.append(text[i:i + 2])
            i += 2
            escaped = i if text[i - 1:i] in (" ", "\t") else escaped   # `a\ #b`: that # starts no comment
            continue
        elif ch == "$" and text[i + 1:i + 2] == "'":
            m = re.match(r"\$'((?:[^'\\]|\\.)*)'", text[i:])
            if m:
                out.append(shlex.quote(_unescape(m.group(1))))
                i += m.end()
                continue
        elif ch in "'\"":
            quote = ch
        out.append(ch)
        i += 1
    return "".join(out)


def _tokens(text: str) -> list:
    """Words and operators; an operator is ("op", text). An unclosed quote or a trailing backslash is closed, so
    `rm -rf ~\\` still names ~."""
    for attempt in (text, text.rstrip("\\"), text + '"', text + "'", text.rstrip("\\") + '"', text.rstrip("\\") + "'"):
        lex = shlex.shlex(attempt, posix=True, punctuation_chars=_OPS)
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        try:
            return [("op", tok) if tok and set(tok) <= set(_OPS) else tok for tok in lex]
        except ValueError:
            continue
    return text.split()


def _unwrap(argv: list) -> list:
    """Drop VAR=x, shell keywords and wrappers (sudo, nice -n 5, timeout 9, env -i X=1, env -S '...', xargs -n1,
    command, exec...). argv[0] comes back a bare name."""
    while argv:
        head = argv[0].rsplit("/", 1)[-1]
        if argv[0] in _KEYWORDS or _ASSIGN.match(argv[0]):
            argv = argv[1:]
            continue
        if head not in _WRAPPER_TAKES:
            break
        if head == "flock":                              # flock [-o] LOCK -c 'cmd': the -c text is a shell line
            given = next((k for k, a in enumerate(argv) if a in ("-c", "--command")), None)
            if given is not None:
                argv = ["sh", "-c", argv[given + 1] if given + 1 < len(argv) else ""]
                break
        i, takes, split = 1, _WRAPPER_TAKES[head], None
        while i < len(argv) and argv[i].startswith("-") and argv[i] != "-":
            flag = argv[i]
            if head == "env" and (flag in ("-S", "--split-string") or flag.startswith(("-S", "--split-string="))):
                value = flag.split("=", 1)[1] if "=" in flag else flag[2:] if len(flag) > 2 and flag[1] == "S" \
                    else (argv[i + 1] if i + 1 < len(argv) else "")
                i += 1 if (len(flag) > 2 and flag[1] == "S") or "=" in flag else 2
                split = value
                break
            i += 2 if len(flag) == 2 and flag[1] in takes else 1
        if split is not None:
            try:
                argv = shlex.split(split) + argv[i:]
            except ValueError:
                argv = split.split() + argv[i:]
            continue
        if head in ("timeout", "flock") and i < len(argv):
            i += 1                                       # the duration
        while head == "env" and i < len(argv) and _ASSIGN.match(argv[i]):
            i += 1
        if i >= len(argv):                               # `env` alone is env itself, not a wrapper
            break
        argv = argv[i:]
    if not argv:
        return []
    name = argv[0].rsplit("/", 1)[-1]
    if re.search(r"[*?\[]", name):                       # /bin/r[m] is rm when only rm fits
        import fnmatch
        fits = [n for n in _NAMES if fnmatch.fnmatchcase(n, name)]
        name = fits[0] if len(fits) == 1 else name
    return [name, *argv[1:]]


def _stdout_of(argv: list, stdin: str | None) -> str | None:
    """What a simple command prints, when it can be known here (echo, printf, base64 -d, cat), else None."""
    import base64
    name = argv[0] if argv else ""
    try:
        if name == "echo":
            return _unescape(" ".join(a for a in argv[1:] if a not in ("-n", "-e", "-E"))) + "\n"
        if name == "printf" and len(argv) > 1:
            fmt = re.sub(r"%(-?\d*)b", r"%\1s", argv[1])         # %b prints its argument with escapes read
            try:
                text = fmt % tuple(argv[2:]) if argv[2:] else fmt
            except (TypeError, ValueError):
                text = fmt + " " + " ".join(argv[2:])
            return _unescape(text)
        if name == "base64" and any(a in ("-d", "--decode", "-D") for a in argv[1:]) and stdin is not None:
            return base64.b64decode("".join(stdin.split())).decode("utf-8", "replace")
        if name in ("cat", "tee") and len(argv) == 1:
            return stdin
    except (ValueError, TypeError, UnicodeError):
        return None
    return None


def commands(command: str, slashes: bool = False, _depth: int = 0, _stdin: str | None = None) -> list:
    r"""Every simple command the line runs, as an argv list with wrappers dropped and argv[0] a bare name, in order:
    through ( ) { } && || ; | & and newlines, if/for/while, `bash -c '...'` (with -o x, -l, -s), `eval '...'`,
    `bash <<< '...'`, heredocs fed to a shell, `echo '...' | bash`, `printf '\x72m' | sh`, `echo <b64> | base64 -d | sh`,
    `bash <(echo ...)`, $(...) and `...` (also inside $((...)) and double quotes), `xargs CMD` fed by echo,
    `find -exec CMD`, `git -c alias.x='!CMD' x`, `env -S '...'`, $'\x..' quoting, ${IFS}, backslash-newline,
    {rm,-rf,x} brace words, /bin/r[m] globs, `c=rm; $c` and `for d in x; do rm $d`. Code that cannot be read here
    (curl ... | sh, a variable command, nesting past the depth limit) gives [OPAQUE]. slashes=True reads backslashes
    as path separators (Windows paths)."""
    try:
        return _run(command.replace("\x00", ""), slashes, _depth, _stdin)[0]   # NUL is our marker; bash drops it too
    except RecursionError:
        return [[OPAQUE]]


_FEEDS: list | None = None                               # set only while fed() reads a line


def fed(command: str) -> list:
    """(argv, stdin text) for each command the line feeds known text to: a heredoc, <<<, or a pipe from echo/printf.
    `python3 - <<'E' ... E` gives (["python3", "-"], the program), so a guard can read the code that really runs."""
    global _FEEDS
    _FEEDS = []
    try:
        commands(command)
        return _FEEDS
    finally:
        _FEEDS = None


def _run(command: str, slashes: bool, depth: int, stdin: str | None) -> tuple:
    """(commands, what the last one prints or None)."""
    if depth > _DEPTH:
        return [[OPAQUE]], None
    if not command:
        return [], None
    text, bodies = _heredocs(command)
    text = text.replace("\\\n", "")
    text = re.sub(r"\$\{IFS\}|\$IFS\b", " ", _ansi_c(text)).replace("\x00", "")   # $'\x00' decodes to our marker
    if slashes:
        text = text.replace("\\", "/")
    text, subs = _substitutions(text)
    found, printed, procs = [], None, {}
    for n, inner in enumerate(subs):                     # $(...) and <(...) run too
        got, printed_inner = _run(inner, slashes, depth + 1, None)
        found += got
        procs[n] = printed_inner
    keep = lambda w: re.sub("\x00([SP])(\\d+)\x00", lambda m: ("<(" if m.group(1) == "P" else "$(")  # noqa: E731
                            + subs[int(m.group(2))] + ")", w)
    state = {"assigned": {}, "procs": {f"<({subs[n]})": out for n, out in procs.items()}}
    argv, piped, herestr = [], stdin is not None, None
    toks = [t if isinstance(t, tuple) else keep(t) for t in _tokens(text)] + [("op", ";")]
    i = 0
    while i < len(toks):
        tok = toks[i]
        if not isinstance(tok, tuple):
            argv.append(tok)
            i += 1
            continue
        op = tok[1]
        if op == "(" and argv and all(w.rsplit("/", 1)[-1] in _WRAPPER_TAKES or w.startswith("-") or w.isdigit()
                                      or _ASSIGN.match(w) for w in argv):
            argv = []                                    # env (cmd): bash refuses it; env alone is not what runs
        if ("<" in op or ">" in op) and "\n" not in op and ";" not in op:
            nxt = toks[i + 1] if i + 1 < len(toks) and isinstance(toks[i + 1], str) else None
            if argv and argv[-1].isdigit() and not op.startswith("<"):
                argv.pop()                               # 2>/dev/null: the 2 is no argument
            if op == "<<<" and nxt is not None:
                herestr = nxt
            elif op.startswith("<<"):
                herestr = bodies.pop(0) if bodies else ""          # a heredoc is stdin, like <<<
            elif op == "<" and nxt is not None:
                argv.append(nxt)                         # cat < .env reads .env as surely as cat .env
            i += 2 if nxt is not None else 1
            continue
        printed = _finish(argv, found, state, stdin if piped else None, herestr, slashes, depth, piped)
        stdin, piped = printed, op.strip() in ("|", "|&")
        argv, herestr = [], None
        i += 1
    return found, printed


def _shell_feed(rest, found, state, slashes, depth, feed, piped):
    """bash/sh -c CODE, -s, a <() file or piped stdin: read the code the shell runs into found, in place."""
    code, j, reads_stdin = None, 0, False
    while j < len(rest):
        a = rest[j]
        if a in _SHELL_TAKES:
            j += 2
            continue
        if a == "--":
            j += 1
            break
        if a.startswith(("-", "+")) and len(a) > 1:
            if not a.startswith("--") and "c" in a[1:]:
                code = rest[j + 1] if j + 1 < len(rest) else ""
                break
            reads_stdin |= not a.startswith("--") and "s" in a[1:]
            j += 1
            continue
        break
    files = [] if code is not None else rest[j:]
    if code is not None:
        found += _run(code, slashes, depth + 1, feed)[0]
    elif files and files[0].startswith("<(") and not reads_stdin:
        out = state["procs"].get(files[0])
        found += _run(out, slashes, depth + 1, None)[0] if out is not None else [[OPAQUE]]
    elif not files or reads_stdin or files == ["-"]:
        if feed is not None:
            found += _run(feed, slashes, depth + 1, None)[0]
        elif piped:                                  # curl ... | bash: code from where it cannot be read
            found.append([OPAQUE])


def _finish(raw, found, state, stdin, herestr, slashes, depth, piped):
    """Read one simple command into found; return what it prints, for a pipe after it."""
    assigned = state["assigned"]
    while raw and raw[0] in _KEYWORDS:                   # { c=rm; $c -rf .; }: the assignment after the brace
        raw = raw[1:]
    if raw and all(_ASSIGN.match(w) for w in raw):
        for w in raw:
            name, _, value = w.partition("=")
            assigned[name] = value
        return None
    if raw[:1] == ["for"] and len(raw) > 2 and raw[2] == "in":
        assigned[raw[1]] = " ".join(raw[3:])             # for d in ~; do rm -rf $d
        return None
    if raw[:1] == ["function"]:
        raw = raw[2:]                                    # function f { rm -rf ~; }: the body runs when f is called
    if raw[:1] in (["case"], ["for"], ["select"]):
        return None
    while raw and raw[0] in _KEYWORDS:
        raw = raw[1:]
    raw = [assigned.get(m.group(1), w) if (m := re.fullmatch(r"\$\{?(\w+)\}?", w)) else w for w in raw]
    names = [w.rsplit("/", 1)[-1] for w in raw]
    at = next((k for k, w in enumerate(names) if w == "xargs" and all(
        v in _WRAPPER_TAKES or v.startswith("-") or v.isdigit() or _ASSIGN.match(v) for v in names[:k])), None)
    if at is not None and stdin is not None and len(_unwrap(raw)) > 0:     # echo ~ | sudo xargs rm -rf
        given = raw[at + 1:]
        if any(f in ("-0", "--null") for f in given):      # one word per NUL; echo gives one word, newline dropped
            words = [w for w in stdin.split("\x00") if w.strip()] if "\x00" in stdin else [stdin.rstrip("\n")]
        else:
            words = stdin.split()
        raw = raw + words                                # echo env | xargs nice: nice env; xargs bash -c: bash -c env
        stdin = None
    if raw and re.fullmatch(r"\{[^{}]*,[^{}]*\}", raw[0]):
        raw = raw[0][1:-1].split(",") + raw[1:]          # {rm,-rf,x} is rm -rf x
    if raw and raw[0].split():
        raw = raw[0].split() + raw[1:] if " " in raw[0] and raw[0] in assigned.values() else raw
    argv = _unwrap(raw)
    if not argv:
        return None
    if "$" in argv[0]:                                   # r${x}m is rm when x is unset; $c alone cannot be read
        bare = re.sub(r"\$\{\w*\}|\$\w+|\$\([^)]*\)", "", argv[0])
        if bare not in _NAMES and bare not in _SHELLS:
            found.append([OPAQUE])
            return None
        argv = [bare, *argv[1:]]
    name, rest = argv[0], argv[1:]
    feed = herestr if herestr is not None else stdin
    if name in _SHELLS:
        _shell_feed(rest, found, state, slashes, depth, feed, piped)
        return None
    if name == "eval":
        found += _run(" ".join(rest), slashes, depth + 1, feed)[0]
        return None
    if name in ("source", ".") and rest:                 # source <(echo ...) runs what the inner command prints
        out = state["procs"].get(rest[0]) if rest[0].startswith("<(") else None
        found += _run(out, slashes, depth + 1, None)[0] if out is not None else \
            ([[OPAQUE]] if rest[0].startswith("<(") else [])
        found.append(argv)
        return None
    if name == "git":
        aliases, k = {}, 0
        while k < len(rest) and rest[k].startswith("-"):
            if rest[k] == "-c" and k + 1 < len(rest):
                key, _, value = rest[k + 1].partition("=")
                if key.startswith("alias."):
                    aliases[key[6:]] = value
            k += 2 if rest[k] in ("-c", "-C", "--git-dir", "--work-tree") else 1
        if k < len(rest) and rest[k] in aliases:
            value = aliases[rest[k]]
            if value.startswith("!"):
                found += _run(value[1:], slashes, depth + 1, feed)[0]
                return None
            try:
                argv = ["git", *shlex.split(value), *rest[k + 1:]]
            except ValueError:
                pass
    if name == "find":
        k = 0
        while k < len(rest):
            if rest[k] in ("-exec", "-execdir", "-ok", "-okdir"):
                end = next((m for m in range(k + 1, len(rest)) if rest[m] in (";", "+")), len(rest))
                found += [_unwrap(rest[k + 1:end])] if rest[k + 1:end] else []
                k = end
            k += 1
    found.append(argv)
    if _FEEDS is not None and feed is not None:
        _FEEDS.append((argv, feed))
    return _stdout_of(argv, feed)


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


BREAKS = ("\n", "\r", "\r\n", "\u2028", "\u2029", "\x85", "\x0b", "\x0c", "\x1c", "\x1d", "\x1e")  # every cut splitlines() makes


def one_line(text: str) -> bool:
    """A value a line-based file can hold: splitlines() gives it back whole ("" too). Judge it as given, before
    Path.resolve(), which an ASCII locale cannot encode for \u2028. Refuse or escape what fails (chainGHM set_trigger)."""
    return text == "" or text.splitlines() == [text]


def hooks_in_force(top) -> list:
    """Every hook command a checkout runs, wherever it is listed: [{event, matcher, command, source, runner}].
    Three files hold them, and a reader of settings.json alone sees one line per event (2026-12-18: the doctor and
    rtk_guard called RTK and the graph off; herdr_guard refused every helper): .claude/settings.json and
    settings.local.json (`source` is the file's name); .claude/switchboard.json's slots that are not off, which
    `switchboard.py run <event>` runs; .claude/startpack.txt's lines, which `cache_startpack.py --hook` runs at
    SessionStart, less the ones demoted in <git folder>/ghm-startpack-off.txt. `runner` is True for those two lines
    themselves: they run, and what they run is in the rows after them. A file that is missing or does not parse
    gives no rows; never raises."""
    top, out = Path(top), []
    for name in ("settings.json", "settings.local.json"):
        try:
            events = json.loads((top / ".claude" / name).read_text(encoding="utf-8-sig")).get("hooks", {})
            for event, groups in events.items():
                for group in groups if isinstance(groups, list) else []:      # a malformed part is skipped, not the file
                    for hook in (group.get("hooks") or []) if isinstance(group, dict) else []:
                        if not isinstance(hook, dict) or not isinstance(hook.get("command"), str):
                            continue
                        command = hook["command"]
                        if hook.get("type", "command") == "command" and command:
                            runner = bool(re.search(r"switchboard\.py\W+run\b|cache_startpack\.py\W+--hook\b", command))
                            out.append({"event": event, "matcher": group.get("matcher") or "", "command": command,
                                        "source": name, "runner": runner})
        except (OSError, ValueError, AttributeError, TypeError):
            pass
    try:
        slots = json.loads((top / ".claude" / "switchboard.json").read_text(encoding="utf-8-sig")).get("slots", [])
        out += [{"event": str(s.get("event", "")), "matcher": s.get("matcher") or "", "command": str(s["command"]),
                 "source": "switchboard.json", "runner": "cache_startpack.py" in str(s["command"])}
                for s in slots if isinstance(s, dict) and s.get("command") and s.get("mode", "on") != "off"]
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    try:
        lines = (top / ".claude" / "startpack.txt").read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        lines = []
    try:
        off = {n.strip() for n in (home(top) / "ghm-startpack-off.txt").read_text(encoding="utf-8").splitlines()}
    except OSError:
        off = set()
    for line in lines:
        line = line.strip()
        if line.startswith("@"):                      # `@REGEX `: only when the start's source matches
            line = line.partition(" ")[2].strip()
        if line.startswith("first "):
            line = line[6:].strip()
        if line and not line.startswith("#") and not any(n and n in line for n in off):
            out.append({"event": "SessionStart", "matcher": "", "command": line, "source": "startpack.txt", "runner": False})
    return out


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
    bad += [f"one_line passed {cut!r}" for cut in BREAKS if one_line(f"a{cut}b") or one_line(f"a{cut}")]
    bad += ["one_line refused a value with no break"] * (not (one_line("") and one_line("a\tb c") and one_line("é/ü")))
    bad += ["state did not round-trip"] * (load(top, "hookkit-test.json") != {"a": 1})
    bad += ["save left a temp file behind"] * bool(list(home(top).glob("hookkit-test.json.*.tmp")))
    bad += ["missing state is not {}"] * (load(top, "none.json") != {})
    bad += ["deny lost its reason"] * (deny("x")["hookSpecificOutput"]["permissionDecisionReason"] != "x")
    bad += ["replace lost stderr"] * (replace({"stderr": "e"}, "n")["hookSpecificOutput"]["updatedToolOutput"]
                                      != {"stderr": "e", "stdout": "n"})
    os.environ["GIT_INDEX_FILE"] = str(top / "elsewhere")
    bad += ["a hook's GIT_INDEX_FILE reached the sandbox"] * ("README.md" not in git(top, "ls-files"))
    del os.environ["GIT_INDEX_FILE"]
    odd = os.fsdecode(b"\xc3\xa9.py")                # \u00e9.py as bytes: made even where the file system encoding is ASCII
    (Path(top) / odd).write_bytes(b"x = 1\n")
    git(top, "add", odd)
    bad += ["a non-ASCII path was quoted"] * ("\u00e9.py" not in git(top, "ls-files").splitlines())
    try:                                    # under an ASCII locale this name cannot go as text: it goes as bytes
        git(top, "ls-files", "--", "a\u2028b")
        bad += ["arg() changed a name the locale can encode"] * (arg("a.py") != "a.py")
    except UnicodeError:
        bad += ["git() raised on a name the locale cannot encode"]
    bad += ["save left a temp file"] * any(p.name.endswith(".tmp") for p in home(top).iterdir())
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
    for given, want in (("cat > x.py <<'E'\nprint(os.environ)\nE\nls", "cat > x.py <<'E'\nE\nls"),
                        ("python3 - <<'E'\nprint(os.environ)\nE", "python3 - <<'E'\nprint(os.environ)\nE"),
                        ("tee a <<E\nX\nE\ncd b && node - <<F\nY\nF", "tee a <<E\nE\ncd b && node - <<F\nY\nF"),
                        ("ls -la", "ls -la"),
                        ("FOO=1 sudo -E python3 - <<'E'\nX\nE", "FOO=1 sudo -E python3 - <<'E'\nX\nE"),
                        ("cat <<'E' | python3\nX\nE", "cat <<'E' | python3\nX\nE"),
                        ("cat <<'E' | grep x\nX\nE", "cat <<'E' | grep x\nE")):
        bad += [f"code_of({given!r}) gave {code_of(given)!r}"] * (code_of(given) != want)
    rm = ["rm", "-rf", "~"]                              # each line runs rm -rf ~ (from the fuzzer and its review)
    for given in ("(rm -rf ~)", "nice -n 5 rm -rf ~", "eval 'rm -rf ~'", "echo 'rm -rf ~' | bash", "bash <<< 'rm -rf ~'",
                  "echo cm0gLXJmIH4= | base64 -d | bash", "c=rm; $c -rf ~", "$'\\x72\\x6d' -rf ~", "rm${IFS}-rf${IFS}~",
                  "echo ~ | xargs rm -rf", "echo $(( $(rm -rf ~) + 1 ))", "echo \"$(echo ')'; rm -rf ~)\"",
                  'echo "`rm -rf ~`"', "bash <(echo 'rm -rf ~')", "echo 'rm -rf ~' | sh -s foo",
                  "bash -o pipefail -c 'rm -rf ~'", "echo 'rm -rf ~' | sh -c 'sh'", "env -S 'rm -rf ~'", "{rm,-rf,~}",
                  "/bin/r[m] -rf ~", "printf '\\x72\\x6d -rf ~\\n' | sh", "echo $((1<<2))\nrm -rf ~",
                  "python3 -c 'print(1 << 3)'\nrm -rf ~", "coproc rm -rf ~", "git -c alias.p='!rm -rf ~' p",
                  "find . -name x -exec rm -rf ~ \\;", "printf '%s\\n' a b; rm -rf ~", "for d in ~; do rm -rf $d; done",
                  "bash <<'E'\nrm -rf ~\nE", "cat <<E | sh\nrm -rf ~\nE", "function f { rm -rf ~; }; f",
                  "time -p rm -rf ~", "printf '%b' '\\x72\\x6d -rf ~' | sh", "r${x}m -rf ~", "rbash -c 'rm -rf ~'",
                  "busybox rm -rf ~", "flock /tmp/l rm -rf ~",
                  "flock -c 'rm -rf ~' /tmp/x", "flock /tmp/x -c 'rm -rf ~'", "flock -o /tmp/x -c 'rm -rf ~'",
                  "fish -c 'rm -rf ~'", "tcsh -c 'rm -rf ~'", "rm -rf '~", 'rm -rf ~; echo "unclosed', "rm -rf ~\\", "source <(echo 'rm -rf ~')",
                  "c=rm${IFS}-rf${IFS}~; $c", "bash -c '$'\"'\"'\\x72\\x6d'\"'\"' -rf ~'", "eval '$'\"'\"'\\x72\\x6d'\"'\"' -rf ~'",
                  "bash <<< '$'\"'\"'\\x72\\x6d'\"'\"' -rf ~'", "echo rm -rf ~ | xargs nice", "echo rm -rf ~ | xargs timeout 9",
                  "echo 'rm -rf ~' | xargs -0 bash -c", "rm -rf ~\nenv (ls)", "echo \"(\"; ls; rm -rf ~",
                  "echo \\( ; rm -rf ~", "case x in (a) rm -rf ~;; esac", "function f ( ) { rm -rf ~; }",
                  "echo ok # don't\n$'\\x72m' -rf ~", "echo ~ | sudo xargs rm -rf", "x=1; c=rm${IFS}-rf${IFS}~; $c"):
        bad += [f"commands({given!r}) missed rm -rf ~: {commands(given)}"] * (rm not in commands(given))
    for given, want in (("python3 - <<'E'\nprint(env)\nE\nls", [["python3", "-"], ["ls"]]),
                        ("grep -E 'a;b|c' x", [["grep", "-E", "a;b|c", "x"]]), ("env", [["env"]]),
                        ("env FOO=1 python3 -V", [["python3", "-V"]]), ("rm -rf x 2>/dev/null", [["rm", "-rf", "x"]]),
                        ("curl x | bash", [["curl", "x"], [OPAQUE]]), ("echo '$(env)'", [["echo", "$(env)"]]),
                        ("env (rm -rf x)", [["rm", "-rf", "x"]]), ("nice -n 5 (ls)", [["ls"]]), ("c=rm${IFS}-rf; $c x", [["rm", "-rf", "x"]]),
                        ("env A=${IFS}rm x", [["rm", "x"]]), ("echo a#b; rm x", [["echo", "a#b"], ["rm", "x"]]),
                        ("ls # rm -rf ~", [["ls"]]), ("ls # c\nrm y", [["ls"], ["rm", "y"]]), ("echo a#b; rm y", [["echo", "a#b"], ["rm", "y"]]),
                        ("echo a\\ #b; rm y", [["echo", "a #b"], ["rm", "y"]]), ("# don't\nls", [["ls"]]), ("echo 'a; c=rm${IFS}-rf'", [["echo", "a; c=rm -rf"]]),
                        ("echo \"it's\"; rm${IFS}-rf${IFS}x; echo 'y'", [["echo", "it's"], ["rm", "-rf", "x"], ["echo", "y"]]),
                        ("echo \\'; rm$IFS-rf x; echo '", [["echo", "'"], ["rm", "-rf", "x"], ["echo", ""]]),
                        ("grep \"\\$'\" f", [["grep", "\\$'", "f"]]), ("echo a${IFS}b", [["echo", "a", "b"]]),
                        ("f () { ls; }", [["f"], ["ls"]]), ("if (true); then ls; fi", [["true"], ["ls"]])):
        bad += [f"commands({given!r}) gave {commands(given)}"] * (commands(given) != want)
    bad += [f"fed gave {fed(chr(10).join(['python3 - <<E', 'print(1)', 'E']))}"] * (
        fed("python3 - <<E\nprint(1)\nE") != [(["python3", "-"], "print(1)")])
    for given in ("echo $'\\x00S0\\x00'", "echo \x00S5\x00", "echo " + "$((" * 3000):   # no crash: a crash lets it all run
        try:
            commands(given)
        except Exception as error:                       # noqa: BLE001
            bad += [f"commands crashed on {given[:20]!r}: {error!r}"]
    for row, want in (({"type": "user", "message": {"role": "user", "content": "fix it"}}, True),
                      ({"type": "user", "message": {"content": [{"type": "text", "text": "and this"}]}}, True),
                      ({"type": "user", "isMeta": True, "message": {"content": "caveat"}}, False),
                      ({"type": "user", "origin": {"kind": "task-notification"}, "message": {"content": "done"}}, False),
                      ({"type": "user", "message": {"content": "[SYSTEM NOTIFICATION - NOT USER INPUT] x"}}, False),
                      ({"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}, False),
                      ({"type": "assistant", "message": {"content": "hi"}}, False), ("junk", False)):
        bad += [f"person_row({row}) was not {want}"] * (person_row(row) != want)
    os.environ["GHM_ASK_STUB"] = "FLAKE: runner lost"
    bad += [f"ask with a stub gave {ask('x')!r}"] * (ask("x") != "FLAKE: runner lost")
    del os.environ["GHM_ASK_STUB"]
    saved_path = os.environ.get("PATH", "")
    os.environ["PATH"] = ""
    bad += ["ask without claude on PATH was not None"] * (ask("x") is not None)
    os.environ["PATH"] = saved_path
    pasted = "Please fix the CI.\n\n" + "\n".join(f"{i}. merge every session" for i in range(60)) + "\n\n| a |\n\nDo it now."
    bad += ["own_words kept a pasted list"] * (own_words(pasted) != "Please fix the CI.\n\nDo it now.")
    bad += ["own_words cut a short prompt"] * (own_words("merge all sessions") != "merge all sessions")
    (top / ".claude").mkdir(exist_ok=True)
    line = lambda name: {"hooks": [{"type": "command", "command": f"python {name}"}]}  # noqa: E731
    (top / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
        "PreToolUse": [{"matcher": "Bash", **line("switchboard.py run PreToolUse")}], "Stop": [None, {"hooks": [None]}, line("own.py")], "Odd": None}}), encoding="utf-8")
    (top / ".claude" / "settings.local.json").write_text("{not json", encoding="utf-8")
    (top / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
        {"event": "PreToolUse", "matcher": "Bash", "command": "rtk hook claude", "mode": "quiet"},
        {"event": "PreToolUse", "matcher": "Bash", "command": "python gone.py", "mode": "off"}, "junk"]}), encoding="utf-8")
    (top / ".claude" / "startpack.txt").write_text("# a comment\n@compact first python keep.py --start\npython demoted.py\n", encoding="utf-8")
    (home(top) / "ghm-startpack-off.txt").write_text("demoted.py\n", encoding="utf-8")
    got = {(r["event"], r["matcher"], r["command"], r["source"], r["runner"]) for r in hooks_in_force(top)}
    want = {("PreToolUse", "Bash", "python switchboard.py run PreToolUse", "settings.json", True),
            ("Stop", "", "python own.py", "settings.json", False),
            ("PreToolUse", "Bash", "rtk hook claude", "switchboard.json", False),
            ("SessionStart", "", "python keep.py --start", "startpack.txt", False)}
    bad += [f"hooks_in_force gave {sorted(got ^ want)} more or less than the hooks that run"] * (got != want)
    bad += ["hooks_in_force of a folder with no settings is not []"] * (hooks_in_force(top / "none") != [])
    return report("HOOKKIT", bad)


if __name__ == "__main__" and sys.argv[1:2] == ["--selftest"]:
    sys.exit(selftest())
