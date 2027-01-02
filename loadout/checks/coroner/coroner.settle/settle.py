"""settle, which of the calls that never got an answer took effect: asked of the disk, not guessed. A turn killed
between a tool call and its result leaves the next one to guess: run it again (a second commit, a second send) or
trust it was done. A child of the coroner, which names a cut call, and of n8n's settling of unanswered calls (an
idea only: no code of theirs), which closes each one as "did not take effect" without looking.

    python settle.py <transcript.jsonl> [<folder the session worked in>]
    python settle.py --hook      SessionStart, source resume or compact: the session's own unanswered calls,
                                 each told once; silent for any other source and when there are none
    python settle.py --selftest

Verdicts: "took effect", "not on disk" (not done, or changed since), "part took effect", "changes nothing" (a call
that only reads) and "cannot tell". It answers for Write, Edit, and for Bash `git commit`, `git push`, `rm`,
`mkdir` and `mv`; everything else is "cannot tell". It reads only, and runs no command of the transcript's.
"""

from __future__ import annotations

import json
import re
import shlex
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.extend([str(HERE), *(str(p / "kits") for p in HERE.parents if p.name == "loadout")])
import hookkit  # noqa: E402

TOLD = "coroner-settled.json"
TAIL = 4_000_000            # bytes of the transcript the hook reads: a result is never further back than its call
SHOWN = 5
READS = {"Read", "Grep", "Glob", "LS", "NotebookRead", "WebFetch", "WebSearch", "TodoRead"}
DID, NOT, PART, NONE, UNSURE = "took effect", "not on disk", "part took effect", "changes nothing", "cannot tell"


def rows(path: Path, tail: int = 0) -> list[dict]:
    """The transcript's main-thread messages; with `tail`, only those in its last `tail` bytes."""
    with open(path, "rb") as f:
        cut = bool(tail) and f.seek(0, 2) > tail
        f.seek(-tail if cut else 0, 2 if cut else 0)
        lines = f.read().split(b"\n")[1 if cut else 0:]
    out = []
    for raw in lines:
        try:
            row = json.loads(raw)
        except (ValueError, RecursionError):
            continue
        if isinstance(row, dict) and row.get("type") in ("user", "assistant") and not row.get("isSidechain"):
            out.append(row)
    return out


def pending(msgs: list[dict]) -> list[dict]:
    """Every tool call with no result anywhere, oldest first, each with the time it was made."""
    calls, answered = {}, set()
    for row in msgs:
        content = (row.get("message") or {}).get("content")
        for part in content if isinstance(content, list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                calls[part.get("id")] = {**part, "at": row.get("timestamp"), "cwd": row.get("cwd")}
            elif part.get("type") == "tool_result":
                answered.add(part.get("tool_use_id"))
    return [call for key, call in calls.items() if key not in answered]


def file_text_lf(path: Path) -> str | None:
    """The file's text with LF ends; None when there is no such file. Raises for one that cannot be compared."""
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_size > TAIL:
        raise ValueError
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def written(inp: dict, at: Path) -> tuple[str, str]:
    held = file_text_lf(at / inp["file_path"])
    same = held is not None and held == inp["content"].replace("\r\n", "\n")
    return (DID, "the file holds what was written") if same else (NOT, "the file does not hold what was to be written")


def edited(inp: dict, at: Path) -> tuple[str, str]:
    held = file_text_lf(at / inp["file_path"])
    old, new = (inp[key].replace("\r\n", "\n") for key in ("old_string", "new_string"))
    if held is None or not old:
        return UNSURE, "no file, or nothing to look for"
    has_old, has_new = old in held, bool(new) and new in held
    if old in new:              # an insertion leaves the old text inside the new
        done, undone = has_new, has_old and not has_new
    elif new in old:            # a deletion: the new text was there before
        done, undone = not has_old and (has_new or not new), has_old
    else:
        done, undone = has_new and not has_old, has_old and not has_new
    if done:
        return DID, "the new text is in the file"
    return (NOT, "the old text is still there") if undone else (UNSURE, "the file matches neither side")


def subject(command: str) -> str:
    """The first line of a commit's message, from -m "..." or the here-document form; "" when it is not literal."""
    flag = r"(?:\s-[a-zA-Z]*m|\s--message)(?:\s+|=)?"
    found = (re.search(flag + r"\"\$\(cat <<-?\s*['\"]?\w+['\"]?\n\s*([^\n]+)", command)
             or re.search(flag + r"'([^']*)'", command) or re.search(flag + r'"([^"$`\\]*)"', command))
    return found.group(1).strip().split("\n")[0].strip() if found else ""


def committed(command: str, at: Path, since: str) -> tuple[str, str]:
    said, moved = subject(command), re.search(r"\bgit\s+-C\s+(\"[^\"]+\"|\S+)\s+commit\b", command)
    if moved:
        at = at / moved.group(1).strip('"')
    try:
        start = datetime.fromisoformat(since.replace("Z", "+00:00")) - timedelta(seconds=5)
    except (AttributeError, ValueError):
        return UNSURE, "no time for the call"
    if not said or len(re.findall(r"\bcommit\b\s+-", command)) != 1 or not hookkit.git(at, "rev-parse", "--git-dir"):
        return UNSURE, "no literal message to look for"
    log = hookkit.git(at, "log", "--all", f"--since={start.isoformat()}", "--format=%h%x09%s")
    sha = next((entry.split("\t")[0] for entry in log.splitlines() if entry.split("\t", 1)[-1] == said), "")
    if not sha:
        return NOT, "no commit with that message since the call"
    rest = re.sub(r"(?s)^.*?\n\s*EOF\s*\n\s*\)", "", command[command.rindex(said) + len(said):])
    if re.search(r"(?:&&|\|\||;)\s*\S", rest):
        return PART, f"committed as {sha}; what follows the commit cannot be told"
    return DID, f"committed as {sha}"


def pushed(words: list[str], at: Path) -> tuple[str, str]:
    branch = hookkit.git(at, "branch", "--show-current").strip()
    named = [w for w in words if not w.startswith("-")]
    if any(w not in ("-u", "--set-upstream") for w in words if w.startswith("-")) or named[1:] not in ([], [branch]):
        return UNSURE, "not a push of this branch alone"
    behind = hookkit.git(at, "rev-list", "--count", "@{u}..HEAD").strip()
    if not behind:
        return UNSURE, "no upstream to compare with"
    return (DID, "the upstream here holds HEAD") if behind == "0" else (NOT, f"{behind} commit(s) not in the upstream")


def shell(command: str, at: Path, since: str) -> tuple[str, str]:
    moved = re.match(r"\s*cd\s+(\"[^\"$`]+\"|'[^']+'|[^\s;&|$`\"']+)\s*&&\s*", command)
    if moved:
        at, command = at / moved.group(1).strip("\"'"), command[moved.end():]
    if re.search(r"\bgit\b[^\n;&|]*\scommit\s+-", command):
        return committed(command, at, since)
    if re.search(r"[;&|<>$`*?{}\[\]\n~\\]", command):
        return UNSURE, "a compound or expanding command"
    words = shlex.split(command)
    if words[:2] == ["git", "push"]:
        return pushed(words[2:], at)
    verb = words[0] if words else ""
    flags, paths = [w for w in words[1:] if w.startswith("-")], [at / w for w in words[1:] if not w.startswith("-")]
    if verb == "rm" and paths:
        left = sum(p.exists() or p.is_symlink() for p in paths)
        return (NOT, f"{left} still there") if left else (DID, "gone")
    if verb == "mkdir" and paths and set(flags) <= {"-p"}:
        return (DID, "the folder is there") if all(p.is_dir() for p in paths) else (NOT, "no such folder")
    if verb == "mv" and len(paths) == 2 and not flags:
        source, target = paths
        if target.is_dir():
            target = target / source.name
        if source.exists():
            return (UNSURE, "both names exist") if target.exists() else (NOT, "the source is still there")
        return (DID, "moved") if target.exists() else (UNSURE, "neither name is there")
    return UNSURE, "no way to see this one on disk"


def verdict(call: dict, folder: Path) -> tuple[str, str]:
    """(verdict, why) for one unanswered call. `folder` is where the session worked when the call names none."""
    name, inp = call.get("name"), call.get("input") if isinstance(call.get("input"), dict) else {}
    try:
        at = Path(call.get("cwd") or folder)
        if name in READS:
            return NONE, "run it again if you need it"
        if name == "Write":
            return written(inp, at)
        if name == "Edit" and not inp.get("replace_all"):
            return edited(inp, at)
        if name == "Bash" and not inp.get("run_in_background"):
            return shell(str(inp.get("command", "")), at, call.get("at"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return UNSURE, "no way to see this one on disk"


def line(call: dict, folder: Path) -> str:
    inp = call.get("input") if isinstance(call.get("input"), dict) else {}
    target = next((inp[k] for k in ("file_path", "command", "path", "pattern", "url") if inp.get(k)), "")
    target = " ".join(str(target).split())
    said, why = verdict(call, folder)
    return f"{call.get('name', '?')} {target[:79] + '…' if len(target) > 80 else target}  on disk: {said} ({why})"


def report(calls: list[dict], folder: Path) -> str:
    more = [f"  and {len(calls) - SHOWN} older"] if len(calls) > SHOWN else []
    return "\n".join([f"coroner.settle: {len(calls)} tool call(s) here have no result. Do not redo one that took effect."]
                     + ["  " + line(call, folder) for call in calls[-SHOWN:]] + more)


def reply(ev: dict) -> dict | None:
    if ev.get("source") not in ("resume", "compact"):
        return None         # a fresh start reads the previous session: that is the coroner's
    found = pending(rows(Path(ev["transcript_path"]), TAIL))
    if not found:
        return None
    top = hookkit.root(ev)
    told = hookkit.load(top, TOLD, [])
    new = [call for call in found if call.get("id") not in told]
    if not new:
        return None
    hookkit.save(top, TOLD, (told + [call.get("id") for call in new])[-500:])
    return hookkit.context("SessionStart", report(new, Path(ev.get("cwd") or top)))


def selftest() -> int:
    import subprocess
    import os
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        t = Path(tmp).resolve()
        git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c",  # noqa: E731
                                         "commit.gpgsign=false", "-c", "core.autocrlf=false",
                                         "-c", "core.safecrlf=false", "-c", f"core.hooksPath={os.devnull}", *a], cwd=t, capture_output=True, check=True, timeout=30)
        git("init", "-q", "-b", "main")
        (t / "a.py").write_text("x = 2\n", encoding="utf-8")
        (t / "made").mkdir()
        git("add", "a.py")
        git("commit", "-qm", "Fix the parser")
        now = "2000-01-01T00:00:00Z"
        call = lambda name, at=now, **inp: {"name": name, "id": "i", "input": inp, "at": at}  # noqa: E731
        edit = lambda old, new: call("Edit", file_path="a.py", old_string=old, new_string=new)  # noqa: E731
        bash = lambda command, at=now: call("Bash", at, command=command)  # noqa: E731
        want = [
            ("write done", call("Write", file_path="a.py", content="x = 2\n"), DID),
            ("write not done", call("Write", file_path="a.py", content="x = 3\n"), NOT),
            ("write of a missing file", call("Write", file_path="b.py", content=""), NOT),
            ("edit done", edit("x = 1", "x = 2"), DID),
            ("edit not done", edit("x = 2", "x = 9"), NOT),
            ("insertion not done", edit("x = 2", "x = 2\ny = 3"), NOT),
            ("deletion not done", edit("x = 2\n", "x"), NOT),
            ("edit of neither", edit("q", "r"), UNSURE),
            ("commit done", bash('git add a.py && git commit -m "Fix the parser"'), DID),
            ("commit by here-document", bash('git commit -m "$(cat <<\'EOF\'\nFix the parser\n\nbody; more\nEOF\n)"'), DID),
            ("commit then push", bash('git commit -m "Fix the parser" && git push'), PART),
            ("commit not done", bash('git commit -am "Add tests"'), NOT),
            ("an older commit of the same name", bash('git commit -m "Fix the parser"', "2099-01-01T00:00:00Z"), NOT),
            ("push with no upstream", bash("git push"), UNSURE),
            ("rm not done", bash("rm a.py"), NOT),
            ("rm done", bash("rm gone.txt"), DID),
            ("mkdir done", bash("mkdir -p made"), DID),
            ("mv not done", bash("mv a.py b.py"), NOT),
            ("mv into a folder not done", bash("mv a.py made"), NOT),
            ("a pipe is not guessed", bash("rm a.py | tee log"), UNSURE),
            ("a glob is not guessed", bash("rm *.log"), UNSURE),
            ("a read changes nothing", call("Read", file_path="a.py"), NONE),
            ("an unknown tool", call("mcp__mail__send", to="x"), UNSURE),
        ]
        for label, case, expected in want:
            got = verdict(case, t)
            if got[0] != expected:
                bad.append(f"{label}: {got}")
        use = lambda i, name, **inp: {"type": "assistant", "timestamp": now, "message": {"content": [  # noqa: E731
            {"type": "tool_use", "id": i, "name": name, "input": inp}]}}
        res = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "b", "content": "ok"}]}}
        tx = t / "s.jsonl"
        tx.write_text("\n".join(json.dumps(r) for r in (use("a", "Write", file_path="a.py", content="x = 2\n"),
                                                        use("b", "Bash", command="ls"), res)) + "\n", encoding="utf-8")
        if [c["id"] for c in pending(rows(tx))] != ["a"]:
            bad.append("an unanswered call before an answered one was not found")
        with open(tx, "a", encoding="utf-8") as f:     # a kill mid-write leaves half a line
            f.write('{"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "a"')
        if [c["id"] for c in pending(rows(tx))] != ["a"]:
            bad.append("a torn last line was taken for a result")
        if pending(rows(tx, tx.stat().st_size - 5)):
            bad.append("a call cut off by the tail read was counted")
        ev = {"hook_event_name": "SessionStart", "source": "resume", "transcript_path": str(tx), "cwd": str(t)}
        run = lambda e: subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "--hook"],  # noqa: E731
                                       input=json.dumps(e), capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run({**ev, "source": "startup"}).stdout:
            bad.append("spoke at a fresh start")
        first, second = run(ev), run(ev)
        if "took effect" not in first.stdout or second.stdout or first.returncode or second.returncode:
            bad.append(f"the hook did not tell the call once: {first.stdout!r} {second.stdout!r} {first.stderr}")
        broken = run({**ev, "transcript_path": str(t / "none.jsonl")})
        if broken.returncode or broken.stdout:
            bad.append("a missing transcript was not silent")
    for item in bad:
        print("  " + item)
    print("SETTLE FAILED" if bad else f"SETTLE OK ({len(want) + 6} cases)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:] == ["--hook"]:
        hookkit.run(reply)
    sys.stdout.reconfigure(encoding="utf-8")
    if not sys.argv[1:]:
        sys.exit(__doc__)
    left = pending(rows(Path(sys.argv[1])))
    print(report(left, Path(sys.argv[2] if len(sys.argv) > 2 else ".").resolve()) if left else "every call has a result")
